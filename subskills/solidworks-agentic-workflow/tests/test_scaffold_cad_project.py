from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scaffold_cad_project.py"
SPEC = importlib.util.spec_from_file_location("scaffold_cad_project", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ScaffoldCadProjectTests(unittest.TestCase):
    def test_scaffold_project_replaces_project_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = MODULE.scaffold_project(
                "bracket-demo-001", Path(temp_dir) / "bracket"
            )

            self.assertTrue((target / "cad_job.yaml").is_file())
            self.assertTrue((target / "cad_adapter.py").is_file())
            contract = (target / "cad_job.yaml").read_text(encoding="utf-8")
            self.assertIn("id: bracket-demo-001", contract)
            self.assertNotIn("{{PROJECT_ID}}", contract)

    def test_scaffold_project_refuses_non_empty_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "existing"
            target.mkdir()
            (target / "keep.txt").write_text("user data", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                MODULE.scaffold_project("bracket-demo-001", target)

    def test_scaffold_project_rejects_unsafe_project_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                MODULE.scaffold_project("../outside", Path(temp_dir) / "target")


if __name__ == "__main__":
    unittest.main()
