"""MkDocs hook: re-indent nested list items that Crowdin flattens in translations.

Crowdin writes sub-list items with 2 spaces; Python-Markdown needs 4, otherwise
it merges them into the parent list. The English docs nest one level only, so
every list item indented exactly 2 spaces outside a code fence in a translated
page is a flattened sub-item. The fix applies to the Markdown as MkDocs reads
it; files on disk keep Crowdin's indentation.

Registered under `hooks:` in mkdocs.yml.
"""

from __future__ import annotations

import re
from typing import Protocol


class _File(Protocol):
    @property
    def src_uri(self) -> str: ...


class _Page(Protocol):
    @property
    def file(self) -> _File: ...


_FLAT_ITEM = re.compile(r"^  ([-*+]|\d+[.)]) ")


def fix(text: str) -> str:
    in_fence = False
    out: list[str] = []
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        out.append(line if in_fence else _FLAT_ITEM.sub(r"    \1 ", line))
    return "".join(out)


def on_page_markdown(markdown: str, *, page: _Page, **_: object) -> str:
    if page.file.src_uri.split("/")[0] == "en":
        return markdown
    return fix(markdown)
