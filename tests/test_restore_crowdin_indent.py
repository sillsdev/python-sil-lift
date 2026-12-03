from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "restore_crowdin_indent",
    Path(__file__).parent.parent / "scripts" / "restore_crowdin_indent.py",
)
assert _spec and _spec.loader
rci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rci)

EN = "- a\n    - b\n    1. c\n\n::: sil_lift\n    options:\n      show: false\n"
FLAT = "- A\n  - B\n  1. C\n\n::: sil_lift\noptions:\nshow: false\n"
FIXED = "- A\n    - B\n    1. C\n\n::: sil_lift\n    options:\n      show: false\n"


def test_restores_nested_lists_and_directive_options() -> None:
    assert rci.restore_text(EN, FLAT) == FIXED


def test_idempotent_and_line_count_mismatch() -> None:
    assert rci.restore_text(EN, FIXED) == FIXED
    assert rci.restore_text(EN, "- A\n") is None


def test_does_not_indent_translated_prose() -> None:
    assert rci.restore_text("    text\n", "texto\n") == "texto\n"


def test_run_rewrites_and_check_mode(tmp_path: Path) -> None:
    (tmp_path / "en").mkdir()
    (tmp_path / "es").mkdir()
    (tmp_path / "en" / "p.md").write_text(EN, encoding="utf-8", newline="")
    target = tmp_path / "es" / "p.md"
    target.write_text(FLAT.replace("\n", "\r\n"), encoding="utf-8", newline="")
    assert rci.run(tmp_path, check=True) == 1
    assert target.read_bytes() == FLAT.replace("\n", "\r\n").encode()
    assert rci.run(tmp_path, check=False) == 0
    assert target.read_bytes() == FIXED.replace("\n", "\r\n").encode()
    assert rci.run(tmp_path, check=True) == 0


def test_skips_mismatched_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "en").mkdir()
    (tmp_path / "es").mkdir()
    (tmp_path / "en" / "p.md").write_text(EN, encoding="utf-8")
    (tmp_path / "es" / "p.md").write_text("x\n", encoding="utf-8")
    assert rci.run(tmp_path, check=False) == 1
    assert "skipped" in capsys.readouterr().err
