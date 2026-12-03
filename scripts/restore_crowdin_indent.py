"""Restore indentation that Crowdin strips from translated Markdown.

Crowdin's Markdown export re-indents nested list items (4 spaces to 2 or 0) and
the YAML options under a mkdocstrings `:::` directive. Python-Markdown then
flattens the sub-lists and renders the options as literal text. Translated files
keep the English line count, so each line is compared with its English source:

- a nested list item in English keeps its indentation when the translated line
  is still a list item with the same marker;
- an indented line that Crowdin left untranslated (code, `options:` keys) gets
  its English indentation back.

Usage: python scripts/restore_crowdin_indent.py [--check] [--docs DIR]

Run it on the `crowdin_main` branch before merging the Crowdin PR. `--check`
changes nothing and exits 1 if any file would change.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_DOCS = Path("docs")
SOURCE_LANG = "en"
_LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])(\s)")


def _indent(line: str) -> str:
    return line[: len(line) - len(line.lstrip(" \t"))]


def _restore_line(source: str, translated: str) -> str:
    want = _indent(source)
    if not want or _indent(translated) == want:
        return translated
    src_item = _LIST_ITEM.match(source)
    tr_item = _LIST_ITEM.match(translated)
    if src_item and tr_item:
        same_kind = src_item.group(2)[-1] == tr_item.group(2)[-1] and (
            src_item.group(2).isdigit() == tr_item.group(2).isdigit()
        )
        if same_kind:
            return want + translated.lstrip(" \t")
    elif source.strip() == translated.strip():
        return want + translated.lstrip(" \t")
    return translated


def restore_text(source: str, translated: str) -> str | None:
    """Return `translated` with indentation restored, or None if the line counts differ."""
    src_lines = source.splitlines(keepends=True)
    tr_lines = translated.splitlines(keepends=True)
    if len(src_lines) != len(tr_lines):
        return None
    return "".join(_restore_line(s, t) for s, t in zip(src_lines, tr_lines, strict=True))


def run(docs: Path, check: bool) -> int:
    source_root = docs / SOURCE_LANG
    changed: list[Path] = []
    skipped: list[Path] = []
    for lang_root in sorted(p for p in docs.iterdir() if p.is_dir() and p.name != SOURCE_LANG):
        for path in sorted(lang_root.rglob("*.md")):
            source_path = source_root / path.relative_to(lang_root)
            if not source_path.is_file():
                continue
            # newline="" keeps the file's own line endings, so only indentation changes.
            with path.open(encoding="utf-8", newline="") as f:
                current = f.read()
            with source_path.open(encoding="utf-8", newline="") as f:
                source = f.read()
            fixed = restore_text(source, current)
            if fixed is None:
                skipped.append(path)
            elif fixed != current:
                changed.append(path)
                if not check:
                    with path.open("w", encoding="utf-8", newline="") as f:
                        f.write(fixed)
    for path in skipped:
        print(f"skipped (line count differs from English; fix by hand): {path}", file=sys.stderr)
    verb = "would change" if check else "restored"
    for path in changed:
        print(f"{verb}: {path}")
    print(f"{len(changed)} file(s) {verb.replace('would change', 'need changes')}")
    return 1 if (check and changed) or skipped else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--check", action="store_true", help="report only; exit 1 if changes needed"
    )
    parser.add_argument("--docs", type=Path, default=DEFAULT_DOCS, help="docs root (default: docs)")
    args = parser.parse_args(argv)
    return run(args.docs, args.check)


if __name__ == "__main__":
    sys.exit(main())
