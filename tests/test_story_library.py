"""Exercise the public CLI with fictional data in a fresh store per test."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "story_library.py"


def person(record_id="p1", role="棋友"):
    return {
        "id": record_id, "name": "小禾",
        "user_facts": [{"key": "role", "text": role}], "user_preferences": [],
    }


def story(record_id="x1", **fields):
    return {
        "schema_version": 1, "id": record_id, "kind": "event", "name": "学折纸",
        "user_facts": [{"key": "activity", "text": "学折纸船。"}],
        "generated_details": [], "adaptations": [], "user_preferences": [],
        "mother_story": {
            "question": "Describe a skill you learnt.", "outline": ["折纸船"],
            "answer": "I learnt to fold a paper boat.", "status": "draft",
        },
        **fields,
    }


class StoryLibraryTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.store = Path(temporary.name) / "library"
        self.profile = self.store / "profiles" / "local"

    def cli(self, *args, data=None, reject=False):
        process = subprocess.run(
            [sys.executable, "-B", SCRIPT, "--store", self.store, *args],
            input=json.dumps(data, ensure_ascii=False) if data is not None else "",
            capture_output=True, encoding="utf-8", timeout=10,
        )
        self.assertEqual(process.returncode, 2 if reject else 0, (args, process.stderr))
        if reject:
            self.assertEqual(process.stdout, "")
            self.assertTrue(process.stderr.startswith("Error:"), process.stderr)
            return
        return json.loads(process.stdout)

    def save(self, data, revision=0, *, reject=False):
        command = "save" if "kind" in data else "save-person"
        result = self.cli(command, data["id"], "--input", "-", "--expected-revision",
                          str(revision), data=data, reject=reject)
        if not reject:
            self.assertEqual(result["revision"], revision + 1)

    def index(self, *args):
        rows = self.cli(*args)
        self.assertTrue(all("user_facts" not in row and "mother_story" not in row for row in rows))
        return {row["id"]: row["revision"] for row in rows}

    def files(self):
        return {path.relative_to(self.profile): path.read_bytes()
                for path in self.profile.rglob("*") if path.is_file()}

    def test_read_only_discovery_and_legacy_store_without_lock(self):
        self.assertEqual(self.cli("people"), [])
        self.assertEqual(self.cli("list"), [])
        self.assertFalse(self.store.exists())
        legacy = story(revision=1, updated_at="2024-01-01T00:00:00+00:00")
        path = self.profile / "stories" / "x1.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(legacy), encoding="utf-8")
        before = self.files()
        self.assertEqual(self.index("list"), {"x1": 1})
        self.assertEqual(self.cli("get", "x1"), legacy)
        self.assertEqual(self.files(), before)
        self.save(dict(legacy, name="纸船"), 1)
        self.assertEqual(self.cli("get", "x1")["name"], "纸船")
        self.save(story("x2"))
        self.assertEqual(self.index("list"), {"x1": 2, "x2": 1})

    def test_same_name_and_incremental_updates(self):
        self.save(person())
        self.save(person("p2", "同桌"))
        self.save(story(person_id="p1"))
        original = self.cli("get", "x1")
        updated = self.cli("get-person", "p1")
        updated["user_facts"].append({"key": "hobby", "text": "喜欢手工。"})
        self.save(updated, 1)
        self.save(story("x2", name="学折纸鹤", person_id="p1", mother_story=None,
                        user_facts=[{"key": "activity", "text": "学折纸鹤。"}]))
        self.assertEqual(self.index("people"), {"p1": 2, "p2": 1})
        self.assertEqual(self.index("list", "--person", "p1"), {"x1": 1, "x2": 1})
        self.assertEqual(self.index("list", "--person", "p2"), {})
        self.assertEqual(self.cli("get-person", "p1")["user_facts"], updated["user_facts"])
        self.assertEqual(self.cli("get-person", "p2")["user_facts"], person("p2", "同桌")["user_facts"])
        self.assertEqual(self.cli("get", "x1"), original)

    def test_facts_before_draft(self):
        detail = {"key": "paper", "text": "用了一张蓝纸。", "status": "draft"}
        version = {"question": "Describe a craft.", "fit": "direct", "reason": "折纸",
                   "answer": "I made a paper boat.", "status": "draft"}
        self.save(story(mother_story=None, user_facts=[]), reject=True)
        self.save(story(mother_story=None, generated_details=[detail]), reject=True)
        self.save(story(mother_story=None, adaptations=[version]), reject=True)
        self.save(story(mother_story=None))
        saved = self.cli("get", "x1")
        self.assertIsNone(saved["mother_story"])
        saved["mother_story"] = story()["mother_story"]
        self.save(saved, 1)
        drafted = self.cli("get", "x1")
        self.assertEqual(drafted["mother_story"], story()["mother_story"])
        self.assertEqual(drafted["user_facts"], story()["user_facts"])

    def test_invalid_links_and_stale_writes_leave_records_untouched(self):
        self.save(person())
        self.save(person("p2"))
        self.save(story(person_id="p1"))
        before = self.files()
        self.save(story("x2", person_id="missing"), reject=True)
        self.save(story(person_id="p2"), 1, reject=True)
        self.save(person(role="邻居"), reject=True)
        self.save(story(name="过期修改"), 2, reject=True)
        self.save(dict(person(), revision=0), 1, reject=True)
        self.cli("pause-person", "p1", "--expected-revision", "0", reject=True)
        self.cli("delete", "x1", "--expected-revision", "2", reject=True)
        self.assertEqual(self.files(), before)
        self.assertEqual(self.cli("--profile", "other", "people", "--all"), [])
        self.assertEqual(self.cli("--profile", "other", "list", "--all"), [])
        self.save(story(name="纸船"), 1)
        self.assertEqual(self.cli("get", "x1")["person_id"], "p1")

    def test_resuming_a_person_respects_individually_paused_stories(self):
        self.save(person())
        self.save(story(person_id="p1"))
        self.save(story("x2", person_id="p1"))
        self.save(story("x3"))
        self.cli("pause", "x2", "--expected-revision", "1")
        self.cli("pause-person", "p1", "--expected-revision", "1")
        self.assertEqual(self.index("people"), {})
        self.assertEqual(self.index("people", "--all"), {"p1": 2})
        self.assertEqual(self.index("list"), {"x3": 1})
        self.assertEqual(self.index("list", "--all", "--person", "p1"), {"x1": 1, "x2": 2})
        self.cli("get-person", "p1", reject=True)
        self.cli("get", "x1", reject=True)
        self.assertTrue(self.cli("get-person", "p1", "--all")["paused"])
        self.assertEqual(self.cli("get", "x1", "--all")["revision"], 1)
        self.save(story("x2", paused=False), 2, reject=True)
        self.cli("resume-person", "p1", "--expected-revision", "2")
        self.assertEqual(self.index("people"), {"p1": 3})
        self.assertEqual(self.index("list"), {"x1": 1, "x3": 1})
        self.cli("get", "x2", reject=True)
        self.assertTrue(self.cli("get", "x2", "--all")["paused"])
        self.cli("resume", "x2", "--expected-revision", "2")
        self.assertEqual(self.index("list"), {"x1": 1, "x2": 3, "x3": 1})

    def test_person_deletion_requires_exact_versions_and_clears_history(self):
        self.save(person("p2"))
        self.save(story("x3", person_id="p2"))
        unrelated = self.files()
        self.save(person())
        self.save(story(person_id="p1"))
        self.save(story("x2", person_id="p1"))
        self.cli("pause", "x2", "--expected-revision", "1")
        before = self.files()
        self.assertTrue(any(path.parts[:2] == ("history", "x2") for path in before))
        command = ("delete-person", "p1", "--expected-revision")
        for revision, links in [
            ("2", ["x1:1", "x2:2"]), ("1", ["x1:1"]), ("1", ["x1:1", "x2:1"]),
            ("1", ["x1:1", "x2:2", "x3:1"]), ("1", ["x1:1", "x2:2", "x2:2"]),
        ]:
            with self.subTest(revision=revision, links=links):
                self.cli(*command, revision, "--stories", *links, reject=True)
                self.assertEqual(self.files(), before)
        self.cli(*command, "1", "--stories", "x2:2", "x1:1")
        self.assertEqual(self.files(), unrelated)
        self.assertEqual(self.index("people", "--all"), {"p2": 1})
        self.assertEqual(self.index("list", "--all"), {"x3": 1})

    def test_missing_evidence_can_remain_unanswered(self):
        item = {"question": "Describe an award you won for a craft.",
                "fit": "needs-detail", "reason": "尚不清楚是否获奖。", "answer": "", "status": "draft"}
        self.save(story(adaptations=[dict(item, fit="direct")]), reject=True)
        self.save(story(adaptations=[item]))
        self.assertEqual(self.cli("get", "x1")["adaptations"], [item])

    def test_link_an_old_story_without_losing_its_pause_or_history(self):
        self.save(story())
        self.cli("pause", "x1", "--expected-revision", "1")
        self.save(person())
        self.save(story(person_id="p1"), 2)
        self.assertEqual(self.index("list"), {})
        self.assertEqual(self.index("list", "--person", "p1", "--all"), {"x1": 3})
        self.assertTrue(self.cli("get", "x1", "--all")["paused"])
        history = self.profile / "history" / "x1"
        self.assertEqual(len(list(history.glob("*.json"))), 2)
        self.cli("delete-person", "p1", "--expected-revision", "1", "--stories", "x1:3")
        self.assertFalse(history.exists())

    def test_delete_one_story_leaves_its_person(self):
        self.save(person())
        self.save(story(person_id="p1"))
        self.cli("delete", "x1", "--expected-revision", "1")
        self.assertEqual(self.index("list", "--all"), {})
        self.assertEqual(self.index("people"), {"p1": 1})
        self.cli("delete-person", "p1", "--expected-revision", "1")
        self.assertEqual(self.index("people", "--all"), {})


if __name__ == "__main__":
    unittest.main()
