"""Re-indent nested list items that Crowdin flattens in translated Markdown.

Crowdin's Markdown export writes sub-list items with 2 spaces; Python-Markdown
needs 4, otherwise it merges them into the parent list. The English docs nest
one level only, so every list item indented exactly 2 spaces outside a code
fence is a flattened sub-item.

Usage: python scripts/restore_crowdin_indent.py [docs-dir]   (default: docs)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

_FLAT_ITEM = re.compile(r"^  ([-*+]|\d+[.)]) ")


def fix(text: str) -> str:
    in_fence = False
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        out.append(line if in_fence else _FLAT_ITEM.sub(r"    \1 ", line))
    return "".join(out)


def main(root: Path) -> None:
    for path in sorted(root.glob("*/**/*.md")):
        if path.relative_to(root).parts[0] == "en":
            continue
        with path.open(encoding="utf-8", newline="") as f:
            text = f.read()
        if (fixed := fix(text)) != text:
            with path.open("w", encoding="utf-8", newline="") as f:
                f.write(fixed)
            print(f"restored: {path}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "docs"))
