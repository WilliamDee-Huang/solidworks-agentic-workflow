"""Collect checksums and freshness evidence for a prepared CAD run."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from job_contract import load_job


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_record(run_dir: Path, item: dict[str, Any]) -> dict[str, Any]:
    path = Path(item["path"])
    if not path.is_absolute():
        path = run_dir / path
    record = {
        "id": item["id"],
        "kind": item.get("kind"),
        "required": item.get("required", True),
        "path": str(path.resolve()),
        "exists": path.is_file(),
        "size_bytes": path.stat().st_size if path.is_file() else 0,
        "modified_at_utc": None,
        "sha256": None,
    }
    if path.is_file():
        record["modified_at_utc"] = datetime.fromtimestamp(
            path.stat().st_mtime, timezone.utc
        ).isoformat()
        record["sha256"] = sha256_file(path)
    return record


def collect(run_dir: str | Path, job_path: str | Path | None = None) -> dict[str, Any]:
    root = Path(run_dir).expanduser().resolve()
    job_file = Path(job_path) if job_path else root / "cad_job.snapshot.yaml"
    job = load_job(job_file)
    records = [artifact_record(root, item) for item in job["outputs"]["required"]]
    required = [record for record in records if record["required"]]
    passed = all(record["exists"] and record["size_bytes"] > 0 for record in required)
    payload = {
        "schema_version": 1,
        "job_id": job["job"]["id"],
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "artifact_gate_passed": passed,
        "artifacts": records,
        "note": "Artifact presence is one gate only; rebuild, geometry, assembly, and visual gates remain mandatory.",
    }
    evidence_path = root / "evidence" / "artifacts.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir")
    parser.add_argument("--job")
    args = parser.parse_args()
    result = collect(args.run_dir, args.job)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["artifact_gate_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
