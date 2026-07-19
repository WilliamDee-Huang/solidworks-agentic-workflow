"""Non-destructive process guard for sequential SolidWorks/Ansys automation."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from dataclasses import asdict, dataclass
from typing import Iterable


SOLIDWORKS_NAMES = {"sldworks"}
ANSYS_NAMES = {
    "runwb2",
    "ansyswbu",
    "mechanical",
    "mapdl",
    "ansyscl",
    "ansysfw",
    "spaceclaim",
    "discovery",
}
HEAVY_NAMES = SOLIDWORKS_NAMES | ANSYS_NAMES


@dataclass(frozen=True)
class ProcessInfo:
    pid: int
    name: str
    session_id: int | None = None


@dataclass(frozen=True)
class GuardDecision:
    allowed: bool
    action: str
    reason: str
    processes: tuple[ProcessInfo, ...]

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["processes"] = [asdict(item) for item in self.processes]
        return payload


def _normalized(name: str) -> str:
    return os.path.splitext(str(name).strip().lower())[0]


def _is_ansys(name: str) -> bool:
    normalized = _normalized(name)
    return normalized in ANSYS_NAMES or re.fullmatch(r"ansys\d+", normalized) is not None


def list_heavy_processes() -> list[ProcessInfo]:
    """List relevant processes using PowerShell without requiring psutil."""
    if os.name != "nt":
        return []
    names = ",".join(f"'{name}'" for name in sorted(HEAVY_NAMES))
    command = (
        f"$n=@({names}); "
        "Get-Process -ErrorAction SilentlyContinue | "
        "Where-Object { $p=$_.ProcessName.ToLowerInvariant(); "
        "$n -contains $p -or $p -match '^ansys[0-9]+$' } | "
        "Select-Object Id,ProcessName,SessionId | ConvertTo-Json -Compress"
    )
    completed = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", command],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "PowerShell process query failed")
    raw = completed.stdout.strip()
    if not raw:
        return []
    payload = json.loads(raw)
    rows = payload if isinstance(payload, list) else [payload]
    return [
        ProcessInfo(
            pid=int(row["Id"]),
            name=_normalized(row["ProcessName"]),
            session_id=int(row["SessionId"]) if row.get("SessionId") is not None else None,
        )
        for row in rows
    ]


def decide(
    target: str,
    processes: Iterable[ProcessInfo],
    *,
    allow_reuse: bool = True,
) -> GuardDecision:
    """Return a deterministic launch/reuse/block decision without killing anything."""
    target = target.lower()
    current = tuple(processes)
    sw = tuple(item for item in current if _normalized(item.name) in SOLIDWORKS_NAMES)
    ansys = tuple(item for item in current if _is_ansys(item.name))

    if target == "solidworks":
        if ansys:
            return GuardDecision(False, "block", "Ansys/Mechanical is already running", current)
        if len(sw) > 1:
            return GuardDecision(False, "block", "multiple SolidWorks processes detected", current)
        if len(sw) == 1:
            if allow_reuse:
                return GuardDecision(True, "reuse", "reuse the existing SolidWorks instance", current)
            return GuardDecision(False, "block", "SolidWorks already running and reuse is disabled", current)
        return GuardDecision(True, "launch", "no heavyweight CAD/CAE process is running", current)

    if target == "ansys":
        if sw:
            return GuardDecision(False, "block", "SolidWorks must be closed before Ansys", current)
        if ansys:
            if allow_reuse:
                return GuardDecision(True, "reuse", "reuse the existing Ansys workflow", current)
            return GuardDecision(False, "block", "Ansys already running and reuse is disabled", current)
        return GuardDecision(True, "launch", "no heavyweight CAD/CAE process is running", current)

    raise ValueError("target must be 'solidworks' or 'ansys'")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("solidworks", "ansys"))
    parser.add_argument("--no-reuse", action="store_true")
    args = parser.parse_args()
    decision = decide(args.target, list_heavy_processes(), allow_reuse=not args.no_reuse)
    print(json.dumps(decision.to_dict(), ensure_ascii=False, indent=2))
    return 0 if decision.allowed else 2


if __name__ == "__main__":
    raise SystemExit(main())
