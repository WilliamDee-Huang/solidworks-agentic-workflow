"""Create the cylinder declared by cad_job.example.yaml."""

from __future__ import annotations

import os
import sys
from pathlib import Path


HERE = Path(__file__).resolve()
REPO_ROOT = HERE.parents[3]
WORKFLOW_SCRIPTS = HERE.parents[1] / "scripts"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(WORKFLOW_SCRIPTS))

from job_contract import load_job  # noqa: E402
from sw_connect import mm  # noqa: E402
from sw_part import extrude_boss, sketch, sketch_circle  # noqa: E402
from sw_review import run_review  # noqa: E402
from sw_session import SolidWorksSession  # noqa: E402


def main() -> None:
    run_dir = Path(os.environ["CAD_RUN_DIR"]).resolve()
    job = load_job(os.environ["CAD_JOB_PATH"])
    parameters = {item["id"]: item["value"] for item in job["parameters"]}

    native_path = run_dir / "native" / "demo_cylinder.SLDPRT"
    step_path = run_dir / "exchange" / "demo_cylinder.step"
    preview_dir = run_dir / "previews"

    session = SolidWorksSession(visible=True)
    model = session.new_part()
    with sketch(model, "Front Plane") as sketch_name:
        sketch_circle(model, 0, 0, mm(parameters["radius"]))
    feature = extrude_boss(model, sketch_name, mm(parameters["length"]))
    if feature is None:
        raise RuntimeError("extrude_boss returned None")
    model.EditRebuild3()
    model.ForceRebuild3(False)
    session.save(model, native_path)
    session.export(model, step_path)
    report, _ = run_review(
        model,
        preview_dir,
        basename="demo_cylinder",
        views=("isometric", "front", "top", "right"),
        expected_outputs=(native_path, step_path),
    )
    if report["evaluation"]["status"] == "fail":
        raise RuntimeError(f"visual review failed: {report['evaluation']['issues']}")
    session.close(model)


if __name__ == "__main__":
    main()
