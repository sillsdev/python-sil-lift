from __future__ import annotations

import importlib.util
from pathlib import Path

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


def test_main_skips_english_and_keeps_crlf(tmp_path: Path) -> None:
    (tmp_path / "en").mkdir()
    (tmp_path / "es").mkdir()
    (tmp_path / "en" / "p.md").write_bytes(b"  - x\r\n")
    (tmp_path / "es" / "p.md").write_bytes(b"- a\r\n  - b\r\n")
    rci.main(tmp_path)
    assert (tmp_path / "en" / "p.md").read_bytes() == b"  - x\r\n"
    assert (tmp_path / "es" / "p.md").read_bytes() == b"- a\r\n    - b\r\n"
