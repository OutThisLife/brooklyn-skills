"""Private Markdown evidence library. Read operations never create files."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid

ROOT = Path(os.environ.get("RESEARCH_HOME", "~/Research")).expanduser().resolve()
KINDS = ("topics", "papers", "evidence", "sources")


def notes():
    for kind in KINDS:
        directory = ROOT / kind
        if directory.is_symlink():
            continue
        for path in directory.glob("*.md"):
            if path.is_file() and not path.is_symlink():
                yield path


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as tmp:
        tmp.write(text)
    os.replace(tmp.name, path)


def record(kind=None, title=None, body=None):
    import fcntl  # Local writers share a POSIX lock. Readers see complete notes.

    os.umask(0o077)
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / ".library.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for folder in KINDS:
            directory = ROOT / folder
            if directory.is_symlink():
                raise SystemExit(f"Unexpected library symlink: {directory}")
            directory.mkdir(exist_ok=True)
        if kind:
            now = datetime.now(timezone.utc)
            slug = re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")[:65] or "note"
            name = f"{now:%Y-%m-%d}-{slug}-{uuid.uuid4().hex[:8]}.md"
            path = ROOT / kind / name
            atomic_write(path, f"# {title}\n\nRecorded {now.isoformat()}\n\n{body}\n")
            print(path)
        lines = ["# Research", ""]
        for path in sorted(notes(), key=lambda p: p.name, reverse=True):
            with path.open(encoding="utf-8") as source:
                label = source.readline().lstrip("# ").strip() or path.stem
            lines.append(f"- [{label}]({path.relative_to(ROOT).as_posix()})")
        atomic_write(ROOT / "index.md", "\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("index", help="Initialize or refresh the generated index")
    commands.add_parser("find").add_argument("terms", nargs="+")
    save = commands.add_parser("save", help="Read Markdown from stdin")
    save.add_argument("kind", choices=KINDS)
    save.add_argument("title")
    args = parser.parse_args()
    if args.action == "find":
        for path in notes():
            text = path.read_text(encoding="utf-8").casefold()
            if all(term.casefold() in text for term in args.terms):
                print(path)
    elif args.action == "save":
        body = sys.stdin.read().strip()
        title = " ".join(args.title.split())
        if not title or not body:
            parser.error("Provide a title and Markdown on stdin.")
        record(args.kind, title, body)
    else:
        record()


if __name__ == "__main__":
    main()
