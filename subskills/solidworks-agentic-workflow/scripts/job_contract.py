"""Validate CAD job YAML and create reproducible run directories."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("PyYAML is required: python -m pip install 'pyyaml>=6.0'") from exc


ALLOWED_MODES = {"create", "modify", "assembly", "batch", "handoff"}
ALLOWED_SOURCE_POLICIES = {"copy-on-write", "new-only"}
JOB_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,79}$")
RUN_SUBDIRS = (
    "source_snapshot",
    "native",
    "exchange",
    "previews",
    "evidence",
    "logs",
    "quarantine",
)


class ContractError(ValueError):
    """Raised when a CAD job contract is incomplete or contradictory."""


def load_job(path: str | Path) -> dict[str, Any]:
    """Load a UTF-8 YAML job file and return a mapping."""
    job_path = Path(path).expanduser().resolve()
    data = yaml.safe_load(job_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ContractError("cad_job.yaml root must be a mapping")
    data["_contract_path"] = str(job_path)
    return data


def _mapping(value: Any, name: str, issues: list[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        issues.append(f"{name} must be a mapping")
        return {}
    return value


def _list(value: Any, name: str, issues: list[str]) -> list[Any]:
    if not isinstance(value, list):
        issues.append(f"{name} must be a list")
        return []
    return value


def _duplicate_ids(items: Iterable[Any]) -> set[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for item in items:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        item_id = str(item["id"])
        if item_id in seen:
            duplicates.add(item_id)
        seen.add(item_id)
    return duplicates


def validate_job(data: dict[str, Any]) -> list[str]:
    """Return all contract issues. An empty list means the contract is valid."""
    issues: list[str] = []
    if data.get("schema_version") != 1:
        issues.append("schema_version must be 1")

    job = _mapping(data.get("job"), "job", issues)
    job_id = job.get("id")
    if not isinstance(job_id, str) or not JOB_ID_RE.fullmatch(job_id):
        issues.append("job.id must be 2-80 ASCII letters, digits, dot, underscore, or hyphen")
    if job.get("mode") not in ALLOWED_MODES:
        issues.append(f"job.mode must be one of {sorted(ALLOWED_MODES)}")

    source = _mapping(data.get("source"), "source", issues)
    if source.get("policy") not in ALLOWED_SOURCE_POLICIES:
        issues.append(f"source.policy must be one of {sorted(ALLOWED_SOURCE_POLICIES)}")
    originals = _list(source.get("originals", []), "source.originals", issues)
    if job.get("mode") in {"modify", "assembly"} and not originals:
        issues.append(f"source.originals is required for {job.get('mode')} mode")

    runtime = _mapping(data.get("runtime"), "runtime", issues)
    if runtime.get("max_parallel_heavy_apps") != 1:
        issues.append("runtime.max_parallel_heavy_apps must be 1")
    if runtime.get("interactive_session_required") is not True:
        issues.append("runtime.interactive_session_required must be true")

    geometry = _mapping(data.get("geometry"), "geometry", issues)
    hard_locks = _list(geometry.get("hard_locks"), "geometry.hard_locks", issues)
    for index, lock in enumerate(hard_locks):
        if not isinstance(lock, dict):
            issues.append(f"geometry.hard_locks[{index}] must be a mapping")
            continue
        if not lock.get("id"):
            issues.append(f"geometry.hard_locks[{index}].id is required")
        if lock.get("value") is None:
            issues.append(f"geometry.hard_locks[{index}].value cannot be null")
        if lock.get("tolerance") is None:
            issues.append(f"geometry.hard_locks[{index}].tolerance is required")
    duplicate_locks = _duplicate_ids(hard_locks)
    if duplicate_locks:
        issues.append(f"duplicate geometry hard-lock ids: {sorted(duplicate_locks)}")

    parameters = _list(data.get("parameters", []), "parameters", issues)
    for index, parameter in enumerate(parameters):
        if not isinstance(parameter, dict):
            issues.append(f"parameters[{index}] must be a mapping")
            continue
        if not parameter.get("id"):
            issues.append(f"parameters[{index}].id is required")
        if parameter.get("value") is None and parameter.get("status") != "unknown":
            issues.append(f"parameters[{index}] has null value and must use status: unknown")
    duplicate_parameters = _duplicate_ids(parameters)
    if duplicate_parameters:
        issues.append(f"duplicate parameter ids: {sorted(duplicate_parameters)}")

    acceptance = _mapping(data.get("acceptance"), "acceptance", issues)
    model_gate = _mapping(acceptance.get("model"), "acceptance.model", issues)
    if model_gate.get("rebuild_errors_max") != 0:
        issues.append("acceptance.model.rebuild_errors_max must be 0")
    preview_gate = _mapping(acceptance.get("previews"), "acceptance.previews", issues)
    required_views = preview_gate.get("required_views")
    if not isinstance(required_views, list) or "isometric" not in required_views:
        issues.append("acceptance.previews.required_views must include isometric")

    outputs = _mapping(data.get("outputs"), "outputs", issues)
    required_outputs = _list(outputs.get("required"), "outputs.required", issues)
    if not required_outputs:
        issues.append("outputs.required must declare at least one artifact")
    for index, output in enumerate(required_outputs):
        if not isinstance(output, dict) or not output.get("id") or not output.get("path"):
            issues.append(f"outputs.required[{index}] needs id and path")
    duplicate_outputs = _duplicate_ids(required_outputs)
    if duplicate_outputs:
        issues.append(f"duplicate output ids: {sorted(duplicate_outputs)}")
    return issues


def canonical_fingerprint(data: dict[str, Any]) -> str:
    """Return a stable SHA-256 fingerprint, excluding the local contract path."""
    clean = {key: value for key, value in data.items() if not key.startswith("_")}
    payload = json.dumps(clean, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def prepare_run(data: dict[str, Any], run_root: str | Path) -> Path:
    """Validate a job and create an isolated, deterministic run ledger."""
    issues = validate_job(data)
    if issues:
        raise ContractError("; ".join(issues))

    now = datetime.now(timezone.utc)
    fingerprint = canonical_fingerprint(data)
    run_name = f"{now.strftime('%Y%m%dT%H%M%SZ')}_{data['job']['id']}_{fingerprint[:8]}"
    run_dir = Path(run_root).expanduser().resolve() / run_name
    run_dir.mkdir(parents=True, exist_ok=False)
    for name in RUN_SUBDIRS:
        (run_dir / name).mkdir()

    snapshot = {key: value for key, value in data.items() if not key.startswith("_")}
    (run_dir / "cad_job.snapshot.yaml").write_text(
        yaml.safe_dump(snapshot, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    state = {
        "schema_version": 1,
        "job_id": data["job"]["id"],
        "run_id": run_name,
        "contract_fingerprint": fingerprint,
        "status": "prepared",
        "stage": "contract_validated",
        "created_at_utc": now.isoformat(),
        "updated_at_utc": now.isoformat(),
    }
    _atomic_json(run_dir / "state.json", state)
    append_event(run_dir, "contract_validated", {"fingerprint": fingerprint})
    return run_dir


def append_event(run_dir: str | Path, event: str, details: dict[str, Any] | None = None) -> None:
    """Append one JSON event to the immutable event stream."""
    record = {
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "details": details or {},
    }
    with (Path(run_dir) / "events.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")


def update_state(run_dir: str | Path, *, status: str, stage: str, **extra: Any) -> None:
    """Update compact state while retaining the append-only event stream."""
    state_path = Path(run_dir) / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state.update(extra)
    state.update({
        "status": status,
        "stage": stage,
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    _atomic_json(state_path, state)
    append_event(run_dir, stage, {"status": status, **extra})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", help="Path to cad_job.yaml")
    parser.add_argument("--run-root", help="Create a run under this directory")
    args = parser.parse_args()
    data = load_job(args.job)
    issues = validate_job(data)
    if issues:
        for issue in issues:
            print(f"ERROR: {issue}")
        return 2
    print(f"VALID {canonical_fingerprint(data)}")
    if args.run_root:
        print(prepare_run(data, args.run_root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
