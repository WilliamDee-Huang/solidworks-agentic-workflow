"""Validate the agentic workflow subskill without requiring SolidWorks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "subskills" / "solidworks-agentic-workflow"
sys.path.insert(0, str(SKILL / "scripts"))

from job_contract import load_job, validate_job  # noqa: E402


def main() -> None:
    skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    if not skill_text.startswith("---\nname: solidworks-agentic-workflow\n"):
        raise AssertionError("subskill SKILL.md frontmatter is invalid")
    manifest = yaml.safe_load((SKILL / "manifest.yaml").read_text(encoding="utf-8"))
    if manifest.get("entrypoint") != "SKILL.md":
        raise AssertionError("manifest entrypoint is invalid")
    json.loads((SKILL / "schemas" / "cad_job.schema.json").read_text(encoding="utf-8"))
    issues = validate_job(load_job(SKILL / "examples" / "cad_job.example.yaml"))
    if issues:
        raise AssertionError("example contract invalid: " + "; ".join(issues))
    print("agentic workflow subskill validation passed")


if __name__ == "__main__":
    main()
