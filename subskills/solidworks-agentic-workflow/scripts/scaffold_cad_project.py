"""Create a portable SolidWorks CAD-agent project from the generic template."""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path


PROJECT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,79}$")
TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".py", ".txt", ".json"}


def template_root() -> Path:
    """Return the repository's generic CAD project template directory."""
    return Path(__file__).resolve().parents[3] / "templates" / "cad-project"


def scaffold_project(project_id: str, target: str | Path) -> Path:
    """Copy the template into an empty target directory.

    The operation is intentionally non-destructive: an existing non-empty
    directory is rejected so a user's project cannot be overwritten silently.
    """
    if not PROJECT_ID_RE.fullmatch(project_id):
        raise ValueError("project_id must be 2-80 ASCII letters, digits, dot, underscore, or hyphen")

    source = template_root()
    if not source.is_dir():
        raise FileNotFoundError(f"template directory does not exist: {source}")

    destination = Path(target).expanduser().resolve()
    if destination.exists():
        if not destination.is_dir():
            raise FileExistsError(f"target is not a directory: {destination}")
        if any(destination.iterdir()):
            raise FileExistsError(f"target must be empty: {destination}")
    else:
        destination.mkdir(parents=True)

    shutil.copytree(source, destination, dirs_exist_ok=True)
    for path in destination.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("{{PROJECT_ID}}", project_id), encoding="utf-8")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--target", required=True, help="new or empty project directory")
    args = parser.parse_args()
    try:
        destination = scaffold_project(args.project_id, args.target)
    except (FileExistsError, FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 2
    print(f"CREATED {destination}")
    print(f"CONTRACT {destination / 'cad_job.yaml'}")
    print(f"ADAPTER {destination / 'cad_adapter.py'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
