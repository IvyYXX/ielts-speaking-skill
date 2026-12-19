#!/usr/bin/env python3
"""Store user-supplied IELTS Part 2 story documents without generating content.

The JSON is authoritative. The Markdown file beside it is for reading.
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


def validate_document(document, story_id: str, *, stored: bool = False):
    object_fields(document, DOCUMENT_FIELDS, "story", {"revision", "updated_at"})
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        raise LibraryError("schema_version must be the integer 1.")
    if document["id"] != story_id:
        raise LibraryError("The document id must match the command's story ID.")
    slug(document["id"])
    text_value(document["name"], "name")
    choice(document["kind"], KINDS, "kind")
    seen_keys = set()
    for collection in ("user_facts", "generated_details"):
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
    mother = document["mother_story"]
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
        text_value(item["answer"], f"{label}.answer", empty=item["fit"] == "unsuitable")
        choice(item["status"], {"draft", "accepted", "superseded"}, f"{label}.status")
    for index, preference in enumerate(array_value(document["user_preferences"], "user_preferences")):
        text_value(preference, f"user_preferences[{index}]")
    if stored or "revision" in document:
        revision = document.get("revision")
        if type(revision) is not int or revision < (1 if stored else 0):
            raise LibraryError("revision must be an integer (at least 1 for saved stories).")
    if stored or "updated_at" in document:
        text_value(document.get("updated_at"), "updated_at")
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
            _plain(item["answer"]) if item["answer"] else "（这个素材不适合此题，未生成答案。）", "",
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

    def current_path(self, story_id: str) -> Path:
        return self.checked(self.stories / f"{slug(story_id)}.json")

    def read_current(self, story_id: str):
        path = self.current_path(story_id)
        if not path.exists():
            raise LibraryError(f"Story {story_id!r} does not exist in profile {self.profile.name!r}.")
        return validate_document(load_json(path), story_id, stored=True)

    def list_stories(self):
        with self.locked() as exists:
            if not exists:
                return []
            self.checked(self.stories, directory=True)
            if not self.stories.exists():
                return []
            result = []
            for path in sorted(self.stories.glob("*.json")):
                item = self.read_current(path.stem)
                result.append({key: item[key] for key in ("id", "name", "kind", "revision")})
            return result

    def get(self, story_id: str):
        with self.locked():
            return self.read_current(story_id)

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

    def save(self, story_id: str, document, expected_revision: int):
        validate_document(document, story_id)
        if "revision" in document and document["revision"] != expected_revision:
            raise LibraryError("The input document revision must match --expected-revision; reload the current story.")
        # Fail missing-profile stale updates before creating any directories.
        self.checked(self.profile, directory=True)
        if expected_revision > 0 and not self.profile.exists():
            raise LibraryError("Revision conflict: the story does not exist (current revision 0).")
        with self.locked(create=True, write=True):
            path = self.current_path(story_id)
            previous = self.read_current(story_id) if path.exists() else None
            actual_revision = previous["revision"] if previous else 0
            if expected_revision != actual_revision:
                raise LibraryError(
                    f"Revision conflict: expected {expected_revision}, current {actual_revision}. "
                    "Reload the story, apply your correction, and retry with its current revision."
                )
            rendered_path = self.checked(path.with_suffix(".md"))
            history_path = self.checked(self.history / story_id, directory=True)
            if not previous and history_path.exists() and any(history_path.iterdir()):
                raise LibraryError("History exists without a current story; inspect the store before recreating this ID.")
            saved = dict(document)
            saved["revision"] = actual_revision + 1
            saved["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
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

    def delete(self, story_id: str, expected_revision: int):
        with self.locked(write=True):
            current = self.read_current(story_id)
            if current["revision"] != expected_revision:
                raise LibraryError(f"Revision conflict: expected {expected_revision}, current {current['revision']}.")
            path = self.current_path(story_id)
            rendered_path = self.checked(path.with_suffix(".md"))
            history_path = self.checked(self.history / story_id, directory=True)
            # Inspect the whole tree before deleting anything; do not follow links.
            if history_path.exists():
                for directory, dirs, files in os.walk(history_path, followlinks=False):
                    for entry in dirs:
                        self.checked(Path(directory) / entry, directory=True)
                    for entry in files:
                        self.checked(Path(directory) / entry)
                shutil.rmtree(history_path)
            rendered_path.unlink(missing_ok=True)
            path.unlink()
            return path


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
    commands.add_parser("list", help="List current stories in this profile.")
    get = commands.add_parser("get", help="Print the current JSON document; the loaded path goes to stderr.")
    get.add_argument("id")
    save = commands.add_parser("save", help="Save a complete JSON document with explicit optimistic concurrency.")
    save.add_argument("id")
    save.add_argument("--input", required=True, type=Path, help="UTF-8 JSON file or - for standard input.")
    save.add_argument("--expected-revision", required=True, type=nonnegative_revision, help="0 to create; current revision to update.")
    delete = commands.add_parser("delete", help="Delete the current story, rendering, and all its history.")
    delete.add_argument("id")
    delete.add_argument("--expected-revision", required=True, type=nonnegative_revision)
    args = parser.parse_args(argv)
    if fcntl is not None:
        os.umask(0o077)
    try:
        library = Library(args.store, args.profile)
        if hasattr(args, "id"):
            slug(args.id)
        if args.command == "list":
            result = library.list_stories()
        elif args.command == "get":
            result = library.get(args.id)
            print(f"Loaded: {library.current_path(args.id)}", file=sys.stderr)
        elif args.command == "save":
            if args.input == Path("-"):
                try:
                    document = json.load(sys.stdin, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
                except (json.JSONDecodeError, UnicodeError) as error:
                    raise LibraryError(f"Invalid input JSON: {error}") from error
            else:
                document = load_json(args.input)
            saved = library.save(args.id, document, args.expected_revision)
            path = library.current_path(args.id)
            print(f"Saved: {path}\nRendered: {path.with_suffix('.md')}", file=sys.stderr)
            result = {"id": saved["id"], "revision": saved["revision"], "path": str(path), "rendered_path": str(path.with_suffix('.md'))}
        else:
            path = library.delete(args.id, args.expected_revision)
            print(f"Deleted current story, rendering, and history: {path}", file=sys.stderr)
            result = {"id": args.id, "deleted_path": str(path)}
        print(json_text(result), end="")
        return 0
    except (LibraryError, OSError, RecursionError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
