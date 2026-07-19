from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scaffold_cad_project.py"
SPEC = importlib.util.spec_from_file_location("scaffold_cad_project", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_scaffold_project_replaces_project_id(tmp_path: Path) -> None:
    target = MODULE.scaffold_project("bracket-demo-001", tmp_path / "bracket")

    assert (target / "cad_job.yaml").is_file()
    assert (target / "cad_adapter.py").is_file()
    contract = (target / "cad_job.yaml").read_text(encoding="utf-8")
    assert "id: bracket-demo-001" in contract
    assert "{{PROJECT_ID}}" not in contract


def test_scaffold_project_refuses_non_empty_target(tmp_path: Path) -> None:
    target = tmp_path / "existing"
    target.mkdir()
    (target / "keep.txt").write_text("user data", encoding="utf-8")

    with pytest.raises(FileExistsError):
        MODULE.scaffold_project("bracket-demo-001", target)


def test_scaffold_project_rejects_unsafe_project_id(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        MODULE.scaffold_project("../outside", tmp_path / "target")
