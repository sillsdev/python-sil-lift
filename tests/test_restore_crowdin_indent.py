from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

_spec = importlib.util.spec_from_file_location(
    "restore_crowdin_indent",
    Path(__file__).parent.parent / "scripts" / "restore_crowdin_indent.py",
)
assert _spec and _spec.loader
rci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rci)


def test_fix_reindents_flattened_items_outside_fences() -> None:
    flat = "- A\n  - B\n  1. C\n```\n  - keep\n```\n"
    assert rci.fix(flat) == "- A\n    - B\n    1. C\n```\n  - keep\n```\n"


def _page(src_uri: str) -> SimpleNamespace:
    return SimpleNamespace(file=SimpleNamespace(src_uri=src_uri))


def test_hook_fixes_translations_and_skips_english() -> None:
    flat = "- a\n  - b\n"
    assert rci.on_page_markdown(flat, page=_page("es/guides/p.md")) == "- a\n    - b\n"
    assert rci.on_page_markdown(flat, page=_page("en/guides/p.md")) == flat
