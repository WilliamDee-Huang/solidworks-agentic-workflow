"""Prepare and run one SolidWorks CAD job in an isolated run directory."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from collect_evidence import collect
from job_contract import ContractError, load_job, prepare_run, update_state
from process_guard import decide, list_heavy_processes


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


def snapshot_sources(job: dict, run_dir: Path) -> list[dict[str, str]]:
    """Copy declared sources and record the only paths adapters should modify."""
    copied: list[dict[str, str]] = []
    destination = run_dir / "source_snapshot"
    for source_text in job.get("source", {}).get("originals", []):
        source = Path(os.path.expandvars(str(source_text))).expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"source CAD does not exist: {source}")
        target = destination / source.name
        if target.exists():
            raise FileExistsError(f"duplicate source basename: {source.name}")
        shutil.copy2(source, target)
        copied.append({"original": str(source), "snapshot": str(target)})
    (run_dir / "source_map.json").write_text(
        json.dumps(copied, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return copied


def run_python_script(script: Path, run_dir: Path, job_snapshot: Path) -> None:
    """Run one CAD script in the current interactive desktop session."""
    env = os.environ.copy()
    env.update({
        "CAD_RUN_DIR": str(run_dir),
        "CAD_JOB_PATH": str(job_snapshot),
        "CAD_SOURCE_MAP_PATH": str(run_dir / "source_map.json"),
        "PYTHONIOENCODING": "utf-8",
    })
    env["SOLIDWORKS_AGENTIC_WORKFLOW_ROOT"] = str(REPOSITORY_ROOT)
    completed = subprocess.run(
        [sys.executable, str(script.resolve())],
        cwd=str(run_dir),
        env=env,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    (run_dir / "logs" / "cad_stdout.log").write_text(completed.stdout, encoding="utf-8")
    (run_dir / "logs" / "cad_stderr.log").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(f"CAD script failed with exit code {completed.returncode}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", help="Path to cad_job.yaml")
    parser.add_argument("--run-root", required=True)
    parser.add_argument("--cad-script", help="Python script that performs the CAD work")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()

    run_dir: Path | None = None
    try:
        job = load_job(args.job)
        run_dir = prepare_run(job, args.run_root)
        copied = snapshot_sources(job, run_dir)
        update_state(
            run_dir,
            status="prepared",
            stage="sources_snapshotted",
            source_snapshot=copied,
        )
        print(run_dir)
        if args.prepare_only:
            return 0

        if not args.cad_script:
            raise ContractError("--cad-script is required unless --prepare-only is used")
        runtime = job["runtime"]
        decision = decide(
            "solidworks",
            list_heavy_processes(),
            allow_reuse=runtime.get("reuse_existing_instance", True),
        )
        if not decision.allowed:
            update_state(
                run_dir,
                status="blocked",
                stage="process_guard_blocked",
                process_guard=decision.to_dict(),
            )
            raise RuntimeError(decision.reason)

        update_state(
            run_dir,
            status="running",
            stage="cad_started",
            process_guard=decision.to_dict(),
        )
        run_python_script(Path(args.cad_script), run_dir, run_dir / "cad_job.snapshot.yaml")
        evidence = collect(run_dir)
        status = "awaiting_review" if evidence["artifact_gate_passed"] else "failed"
        update_state(
            run_dir,
            status=status,
            stage="artifacts_collected",
            artifact_gate_passed=evidence["artifact_gate_passed"],
        )
        return 0 if evidence["artifact_gate_passed"] else 2
    except Exception as exc:
        if run_dir and (run_dir / "state.json").exists():
            update_state(run_dir, status="failed", stage="runner_failed", error=str(exc))
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
