#!/usr/bin/env python3
"""Store user-supplied IELTS Part 2 story documents without generating content.

The JSON is authoritative. Each story has a Markdown copy for reading.
Profiles organize local files, not access-control tenants. This tool uses POSIX
file locks (macOS/Linux), rejects symlinks inside its store, and does no networking.
Choose a trusted location outside the skill directory.
Reads use an existing lock without writing. If no lock exists, reads rely on the
atomic JSON replacement and do not create files or directories.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

try:
    import fcntl
except ImportError:  # pragma: no cover - exercised only on non-POSIX platforms
    fcntl = None


SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STORE = Path.home() / ".ielts-speaking"
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
KINDS = {"person", "place", "object", "event", "activity", "other"}
DOCUMENT_FIELDS = {
    "schema_version", "id", "name", "kind", "user_facts",
    "generated_details", "mother_story", "adaptations", "user_preferences",
}


class LibraryError(Exception):
    """A validation or storage error suitable for showing to the caller."""


def slug(value: str) -> str:
    if not isinstance(value, str) or not SLUG.fullmatch(value):
        raise LibraryError(
            "IDs and profiles must be 1–80 ASCII letters, digits, underscores, "
            "or hyphens, starting with a letter or digit."
        )
    return value


def text_value(value, field: str, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise LibraryError(f"{field} must be a {'possibly empty' if empty else 'nonempty'} string.")
    if any(ord(char) < 32 and char not in "\n\r\t" for char in value):
        raise LibraryError(f"{field} contains an unsupported control character.")
    return value


def object_fields(value, required: set[str], field: str, optional=()):
    if not isinstance(value, dict):
        raise LibraryError(f"{field} must be a JSON object.")
    missing = required - value.keys()
    extra = value.keys() - required - set(optional)
    if missing:
        raise LibraryError(f"{field} is missing: {', '.join(sorted(missing))}.")
    if extra:
        raise LibraryError(f"{field} has unsupported fields: {', '.join(sorted(extra))}.")


def array_value(value, field: str):
    if not isinstance(value, list):
        raise LibraryError(f"{field} must be a JSON array.")
    return value


def choice(value, choices: set[str], field: str):
    if not isinstance(value, str) or value not in choices:
        raise LibraryError(f"{field} must be one of: {', '.join(sorted(choices))}.")


def validate_record(document, record_id: str, *, person=False, stored=False):
    common = {"id", "name", "user_facts", "user_preferences"}
    optional = {"revision", "updated_at", "paused"}
    if person:
        object_fields(document, common, "person", optional)
    else:
        object_fields(document, DOCUMENT_FIELDS, "story", optional | {"person_id"})
        if "person_id" in document:
            slug(document["person_id"])
    if document["id"] != record_id:
        raise LibraryError("The record id must match the command's ID.")
    slug(record_id)
    text_value(document["name"], "name")
    if "paused" in document and type(document["paused"]) is not bool:
        raise LibraryError("paused must be a boolean.")
    if stored or "revision" in document:
        revision = document.get("revision")
        if type(revision) is not int or revision < (1 if stored else 0):
            raise LibraryError("revision must be an integer (at least 1 for a saved record).")
    if stored or "updated_at" in document:
        text_value(document.get("updated_at"), "updated_at")
    for index, preference in enumerate(array_value(document["user_preferences"], "user_preferences")):
        text_value(preference, f"user_preferences[{index}]")
    seen_keys = set()
    for collection in ("user_facts", "generated_details"):
        if collection not in document:
            continue
        for index, item in enumerate(array_value(document[collection], collection)):
            label = f"{collection}[{index}]"
            fields = {"key", "text"}
            if collection == "generated_details":
                fields.add("status")
            object_fields(item, fields, label)
            key = text_value(item["key"], f"{label}.key")
            if key in seen_keys:
                raise LibraryError(f"Fact/detail key {key!r} is duplicated.")
            seen_keys.add(key)
            text_value(item["text"], f"{label}.text")
            if collection == "generated_details":
                choice(item["status"], {"draft", "accepted"}, f"{label}.status")
    if person:
        return document
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        raise LibraryError("schema_version must be the integer 1.")
    choice(document["kind"], KINDS, "kind")
    mother = document["mother_story"]
    if mother is None:
        if not document["user_facts"] or document["generated_details"] != [] or document["adaptations"] != []:
            raise LibraryError("An undrafted story needs facts and cannot include invented details or adaptations.")
        return document
    object_fields(mother, {"question", "outline", "answer", "status"}, "mother_story")
    text_value(mother["question"], "mother_story.question")
    for index, line in enumerate(array_value(mother["outline"], "mother_story.outline")):
        text_value(line, f"mother_story.outline[{index}]")
    text_value(mother["answer"], "mother_story.answer")
    choice(mother["status"], {"draft", "accepted"}, "mother_story.status")
    for index, item in enumerate(array_value(document["adaptations"], "adaptations")):
        label = f"adaptations[{index}]"
        object_fields(item, {"question", "fit", "reason", "answer", "status"}, label)
        text_value(item["question"], f"{label}.question")
        choice(item["fit"], {"direct", "needs-detail", "unsuitable"}, f"{label}.fit")
        text_value(item["reason"], f"{label}.reason")
        text_value(item["answer"], f"{label}.answer", empty=item["fit"] != "direct")
        choice(item["status"], {"draft", "accepted", "superseded"}, f"{label}.status")
    return document


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise LibraryError(f"Duplicate JSON field: {key!r}.")
        result[key] = value
    return result


def _invalid_constant(value):
    raise LibraryError(f"Invalid JSON constant: {value}.")


def load_json(path: Path):
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except (json.JSONDecodeError, UnicodeError) as error:
        raise LibraryError(f"Invalid UTF-8 JSON in {path}: {error}") from error


def json_text(document) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def _plain(value: str) -> str:
    # Prevent story text becoming raw HTML in the human-readable rendering.
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(document) -> str:
    statuses = {"draft": "待采用", "accepted": "已采用", "superseded": "已被修正"}
    fits = {"direct": "直接适用", "needs-detail": "需要补充细节", "unsuitable": "不适合"}
    kinds = {"person": "人物", "place": "地点", "object": "物品", "event": "经历", "activity": "活动", "other": "其他"}
    lines = [
        f"# {_plain(document['name'])}", "",
        f"编号：{document['id']} · 类型：{kinds[document['kind']]} · 版本：{document['revision']}",
        f"更新时间：{document['updated_at']}", "",
        "你可以直接在对话里要求修改这份素材。采用 AI 补写不代表它是真实经历。", "",
        "## 用户提供的素材", "",
    ]
    if "person_id" in document:
        lines.insert(3, f"关联人物编号：{document['person_id']}")
    if document.get("paused"):
        lines.insert(2, "这段经历已暂停推荐。")
    lines.extend(f"- **{_plain(item['key'])}:** {_plain(item['text'])}" for item in document["user_facts"])
    if not document["user_facts"]:
        lines.append("（暂无。）")
    for status, heading in (("draft", "AI补写·待采用"), ("accepted", "AI补写·已采用")):
        lines.extend(["", f"## {heading}", ""])
        details = [item for item in document["generated_details"] if item["status"] == status]
        lines.extend(f"- **{_plain(item['key'])}:** {_plain(item['text'])}" for item in details)
        if not details:
            lines.append("（暂无。）")
    mother = document["mother_story"]
    if mother is None:
        lines.extend(["", "已记录经历，尚未出稿。"])
    else:
        lines.extend(["", "## 母题草稿", "", f"状态：{statuses[mother['status']]}", "", f"**题目：** {_plain(mother['question'])}", "", "### 中文骨架", ""])
        lines.extend(f"{index}. {_plain(line)}" for index, line in enumerate(mother["outline"], 1))
        if not mother["outline"]:
            lines.append("（暂无。）")
        lines.extend(["", "### 英文答案", "", _plain(mother["answer"]), "", "## 串题版本", ""])
        for index, item in enumerate(document["adaptations"], 1):
            lines.extend([
                f"### {index}. {_plain(item['question'])}", "",
                f"适配程度：{fits[item['fit']]} · 状态：{statuses[item['status']]}", "",
                f"**原因：** {_plain(item['reason'])}", "",
                _plain(item["answer"]) if item["answer"] else "（尚未生成适配此题的答案。）", "",
            ])
        if not document["adaptations"]:
            lines.append("（暂无。）")
    lines.extend(["", "## 用户偏好", ""])
    lines.extend(f"- {_plain(item)}" for item in document["user_preferences"])
    if not document["user_preferences"]:
        lines.append("（暂无。）")
    return "\n".join(lines).rstrip() + "\n"


class Library:
    def __init__(self, store: Path, profile: str):
        self.root = store.expanduser().resolve()
        if self.root == SKILL_ROOT or SKILL_ROOT in self.root.parents:
            raise LibraryError("Keep your local story folder outside the skill directory.")
        self.profile = self.root / "profiles" / slug(profile)
        self.people = self.profile / "people"
        self.stories = self.profile / "stories"
        self.history = self.profile / "history"

    def checked(self, path: Path, *, directory: bool = False) -> Path:
        """Reject existing symlinks/non-directories below the configured store."""
        relative = path.relative_to(self.root)
        candidate = self.root
        if candidate.exists() and not candidate.is_dir():
            raise LibraryError(f"Store root is not a directory: {candidate}")
        for index, part in enumerate(relative.parts):
            candidate = candidate / part
            if candidate.is_symlink():
                raise LibraryError(f"Refusing a symlink inside the story store: {candidate}")
            if candidate.exists():
                needs_directory = index < len(relative.parts) - 1 or directory
                if needs_directory and not candidate.is_dir():
                    raise LibraryError(f"Expected a directory: {candidate}")
                if not needs_directory and not candidate.is_file():
                    raise LibraryError(f"Expected a regular file: {candidate}")
        return path

    def mkdir(self, path: Path):
        self.checked(path, directory=True)
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.checked(path, directory=True)

    @contextmanager
    def locked(self, *, create: bool = False, write: bool = False):
        if fcntl is None:
            raise LibraryError("This tool requires POSIX file locks (macOS or Linux).")
        self.checked(self.profile, directory=True)
        if create:
            self.mkdir(self.profile)
        elif not self.profile.exists():
            yield False
            return
        lock_path = self.checked(self.profile / ".lock")
        flags = (os.O_CREAT | os.O_RDWR if write else os.O_RDONLY) | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(lock_path, flags, 0o600)
        except FileNotFoundError:
            if write:
                raise
            # A copied store may have no lock. JSON replacements are atomic,
            # so a read can proceed without needing permission to create one.
            yield True
            return
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
            self.checked(self.profile, directory=True)
            yield True
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def current_path(self, record_id: str, *, person=False) -> Path:
        directory = self.people if person else self.stories
        return self.checked(directory / f"{slug(record_id)}.json")

    def read_current(self, record_id: str, *, person=False):
        path = self.current_path(record_id, person=person)
        if not path.exists():
            raise LibraryError(f"Record {record_id!r} does not exist in profile {self.profile.name!r}.")
        return validate_record(load_json(path), record_id, person=person, stored=True)

    def _records(self, *, person=False):
        directory = self.checked(self.people if person else self.stories, directory=True)
        for path in sorted(directory.glob("*.json")):
            yield self.read_current(path.stem, person=person)

    def _parent_paused(self, item):
        return "person_id" in item and self.read_current(item["person_id"], person=True).get("paused", False)

    def list_stories(self, *, person=False, include_paused=False, owner=None):
        with self.locked() as exists:
            if not exists:
                return []
            result = []
            for item in self._records(person=person):
                if owner and item.get("person_id") != owner:
                    continue
                parent_paused = self._parent_paused(item)
                if not include_paused and (item.get("paused") or parent_paused):
                    continue
                keys = ("id", "name", "kind", "revision", "person_id", "paused")
                summary = {key: item[key] for key in keys if key in item}
                if parent_paused:
                    summary["person_paused"] = True
                result.append(summary)
            return result

    def get(self, record_id: str, *, person=False, include_paused=False):
        with self.locked():
            item = self.read_current(record_id, person=person)
            if not include_paused and (item.get("paused") or self._parent_paused(item)):
                raise LibraryError("Paused material is excluded from practice.")
            return item

    def _stage(self, path: Path, contents: str) -> Path:
        self.checked(path)
        descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
        temporary_path = Path(temporary)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(contents)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise
        return temporary_path

    def _atomic_write(self, path: Path, contents: str):
        temporary = self._stage(path, contents)
        try:
            self.checked(path)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def save(self, record_id: str, document, expected_revision: int, *, person=False):
        validate_record(document, record_id, person=person)
        if document.get("revision", expected_revision) != expected_revision:
            raise LibraryError("The input revision must match --expected-revision.")
        with self.locked(create=expected_revision == 0, write=True) as exists:
            if not exists:
                raise LibraryError("Revision conflict: the record does not exist.")
            path = self.current_path(record_id, person=person)
            previous = self.read_current(record_id, person=person) if path.exists() else None
            actual = previous["revision"] if previous else 0
            if expected_revision != actual:
                raise LibraryError(f"Revision conflict: expected {expected_revision}, current {actual}.")
            saved = dict(document)
            # An ordinary correction cannot drop the link or change recommendation settings.
            old = previous or {}
            if "paused" in old:
                saved.setdefault("paused", old["paused"])
            if saved.get("paused", False) != old.get("paused", False):
                raise LibraryError("Use the pause or resume command to change recommendations.")
            if "person_id" in old and saved.setdefault("person_id", old["person_id"]) != old["person_id"]:
                raise LibraryError("Cannot reassign an existing story to a different person.")
            if "person_id" in saved:
                self.read_current(saved["person_id"], person=True)
            return self._commit(saved, previous, person=person)

    def set_paused(self, record_id, expected_revision, paused, *, person=False):
        with self.locked(write=True):
            previous = self.read_current(record_id, person=person)
            if previous["revision"] != expected_revision:
                raise LibraryError("Revision conflict: reload before changing recommendations.")
            if previous.get("paused", False) == paused:
                return previous
            return self._commit(dict(previous, paused=paused), previous, person=person)

    def _commit(self, saved, previous, *, person=False):
        story_id = saved["id"]
        path = self.current_path(story_id, person=person)
        actual_revision = previous["revision"] if previous else 0
        saved["revision"] = actual_revision + 1
        saved["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if person:
            self.mkdir(self.people)
            self._atomic_write(path, json_text(saved))
            return saved
        rendered_path = self.checked(path.with_suffix(".md"))
        history_path = self.checked(self.history / story_id, directory=True)
        if not previous and history_path.exists() and any(history_path.iterdir()):
            raise LibraryError("History exists without a current story; inspect the store before recreating this ID.")
        contents = json_text(saved)
        markdown = render(saved)
        self.mkdir(self.stories)
        # Stage both renderings before the authoritative JSON is changed.
        json_temp = self._stage(path, contents)
        md_temp = None
        try:
            md_temp = self._stage(rendered_path, markdown)
            if previous:
                self.mkdir(history_path)
                backup = self.checked(history_path / f"{actual_revision:08d}.json")
                backup_md = self.checked(backup.with_suffix(".md"))
                if backup.exists() and load_json(backup) != previous:
                    raise LibraryError(f"Existing history disagrees with current revision: {backup}")
                self._atomic_write(backup, json_text(previous))
                self._atomic_write(backup_md, render(previous))
            self.checked(path)
            self.checked(rendered_path)
            os.replace(json_temp, path)
            try:
                os.replace(md_temp, rendered_path)
            except OSError as error:
                raise LibraryError(
                    f"JSON revision {saved['revision']} was saved at {path}, but the Markdown rendering "
                    f"could not be updated: {error}. JSON remains authoritative."
                ) from error
        finally:
            json_temp.unlink(missing_ok=True)
            if md_temp is not None:
                md_temp.unlink(missing_ok=True)
        return saved

    def _deletion_paths(self, story_id):
        path = self.current_path(story_id)
        rendered = self.checked(path.with_suffix(".md"))
        history = self.checked(self.history / story_id, directory=True)
        if history.exists():
            for directory, dirs, files in os.walk(history, followlinks=False):
                for entry in dirs:
                    self.checked(Path(directory) / entry, directory=True)
                for entry in files:
                    self.checked(Path(directory) / entry)
        return path, rendered, history

    def delete(self, record_id, expected_revision, *, person=False, stories=None):
        with self.locked(write=True):
            current = self.read_current(record_id, person=person)
            if current["revision"] != expected_revision:
                raise LibraryError("Revision conflict: reload before deletion.")
            if person:
                # Include paused stories. Never silently cascade onto a newly added episode.
                linked = {item["id"]: item["revision"] for item in self._records()
                          if item.get("person_id") == record_id}
                if linked != stories:
                    raise LibraryError("Linked stories changed or incomplete. Check list --all --person and all revisions.")
            else:
                linked = {record_id: expected_revision}
            targets = [self._deletion_paths(key) for key in linked]
            for path, rendered, history in targets:
                if history.exists():
                    shutil.rmtree(history)
                rendered.unlink(missing_ok=True)
                path.unlink()
            deleted = self.current_path(record_id, person=person)
            if person:
                deleted.unlink()
            return deleted


def nonnegative_revision(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("revision must be an integer") from error
    if number < 0:
        raise argparse.ArgumentTypeError("revision cannot be negative")
    return number


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=DEFAULT_STORE, help="Local data directory (default: ~/.ielts-speaking).")
    parser.add_argument("--profile", default="local", help="Local organization profile; this is not an authorization boundary.")
    commands = parser.add_subparsers(dest="command", required=True)
    for person in (False, True):
        suffix = "-person" if person else ""
        noun = "person" if person else "story"
        index = commands.add_parser("people" if person else "list", help=f"List active {noun} records.")
        index.add_argument("--all", action="store_true", help="Include paused entries for management.")
        if not person:
            index.add_argument("--person", help="Only this person's linked stories.")
        get = commands.add_parser("get" + suffix, help=f"Read a {noun} record.")
        get.add_argument("id")
        get.add_argument("--all", action="store_true", help="Allow a paused entry for explicit management.")
        for action in ("save", "pause", "resume", "delete"):
            command = commands.add_parser(action + suffix, help=f"{action.capitalize()} a {noun} record.")
            command.add_argument("id")
            command.add_argument("--expected-revision", required=True, type=nonnegative_revision,
                                 help="0 for a new record or its current revision for an update.")
            if action == "save":
                command.add_argument("--input", required=True, type=Path, help="UTF-8 JSON file or - for stdin.")
            if person and action == "delete":
                command.add_argument("--stories", nargs="*", default=[], metavar="ID:REV",
                                     help="Exact list of all linked stories with revisions, including paused ones.")
    args = parser.parse_args(argv)
    if fcntl is not None:
        os.umask(0o077)
    try:
        library = Library(args.store, args.profile)
        action = args.command.removesuffix("-person")
        person = args.command.endswith("-person") or action == "people"
        if hasattr(args, "id"):
            slug(args.id)
        if action in ("list", "people"):
            owner = getattr(args, "person", None)
            result = library.list_stories(person=person, include_paused=args.all,
                                          owner=slug(owner) if owner is not None else None)
        elif action == "get":
            result = library.get(args.id, person=person, include_paused=args.all)
            print(f"Loaded: {library.current_path(args.id, person=person)}", file=sys.stderr)
        elif action == "save":
            if args.input == Path("-"):
                try:
                    document = json.load(sys.stdin, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
                except (json.JSONDecodeError, UnicodeError) as error:
                    raise LibraryError(f"Invalid input JSON: {error}") from error
            else:
                document = load_json(args.input)
            saved = library.save(args.id, document, args.expected_revision, person=person)
            path = library.current_path(args.id, person=person)
            result = {"id": saved["id"], "revision": saved["revision"], "path": str(path)}
            if not person:
                result["rendered_path"] = str(path.with_suffix(".md"))
            print(f"Saved: {path}", file=sys.stderr)
        elif action in ("pause", "resume"):
            saved = library.set_paused(args.id, args.expected_revision, action == "pause", person=person)
            result = {"id": saved["id"], "revision": saved["revision"], "paused": saved.get("paused", False)}
        else:
            stories = {}
            for pair in getattr(args, "stories", []):
                key, _, version = pair.partition(":")
                if key in stories or not re.fullmatch(r"[1-9][0-9]{0,17}", version):
                    raise LibraryError("Expected each linked story once as ID:REV.")
                stories[slug(key)] = int(version)
            path = library.delete(args.id, args.expected_revision, person=person, stories=stories)
            print(f"Deleted: {path}", file=sys.stderr)
            result = {"id": args.id, "deleted_path": str(path)}
        print(json_text(result), end="")
        return 0
    except (LibraryError, OSError, RecursionError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
