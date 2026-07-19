# SolidWorks Agentic Workflow

This subskill adds the missing orchestration layer around SolidWorks COM automation. It does not try to make an LLM a geometry kernel. It makes an agent's CAD work repeatable, inspectable, and recoverable.

## Architecture

```text
request
  -> cad_job.yaml contract
  -> validation + immutable fingerprint
  -> isolated run folder + source snapshot
  -> one-heavy-application process guard
  -> SolidWorks COM generator/modifier
  -> rebuild + geometry/topology checks
  -> assembly mate checks when applicable
  -> native CAD + exchange export
  -> four-view visual review
  -> checksums + structured evidence
  -> accepted / failed / blocked
```

The contract carries project-specific knowledge. The skill carries reusable execution discipline.

## Quick Start

Install the additional YAML dependency:

```powershell
python -m pip install "pyyaml>=6.0"
```

Validate a contract:

```powershell
python scripts\job_contract.py examples\cad_job.example.yaml
```

Create a new project contract and adapter from the generic scaffold:

```powershell
python scripts\scaffold_cad_project.py `
  --project-id my-part-001 `
  --target .\my-part-agent
```

See [`docs/portable-cad-agent-pattern.md`](../../docs/portable-cad-agent-pattern.md)
for the boundary between reusable workflow code and project-specific CAD logic.

Prepare a run without opening SolidWorks:

```powershell
python scripts\run_workflow.py examples\cad_job.example.yaml `
  --run-root .\runs --prepare-only
```

Execute the included demo after SolidWorks is installed and available in the active desktop session:

```powershell
python scripts\run_workflow.py examples\cad_job.example.yaml `
  --run-root .\runs `
  --cad-script examples\create_demo_cylinder.py
```

## Run Folder

Each run is identified by UTC time, job ID, and a contract hash:

```text
runs/<time>_<job-id>_<hash>/
├── cad_job.snapshot.yaml
├── state.json
├── events.jsonl
├── source_snapshot/
├── native/
├── exchange/
├── previews/
├── evidence/
├── logs/
└── quarantine/
```

`state.json` is a compact current view. `events.jsonl` is append-only history. Failed geometry stays in `quarantine/` and is never presented as an accepted candidate.

## Transfer to Another Project

1. Copy `examples/cad_job.example.yaml` and change only project data.
2. Write one small CAD script that consumes `CAD_JOB_PATH` and `CAD_RUN_DIR`.
3. Reuse the root `scripts/sw_*.py` modules instead of reconnecting to COM manually.
4. Add project-specific dimension, topology, and assembly checks to `evidence/`.
5. Keep CAE/CAM as downstream adapters. Close SolidWorks before launching a heavyweight downstream application.

The same pattern works for brackets, fixtures, housings, shafts, mechanisms, configurable assemblies, and parameter studies. The elastic-support example that motivated the workflow is intentionally not embedded as a global rule.

## What Success Means

An accepted run has three kinds of proof:

- semantic: the contract records what was requested and which values were unknown;
- geometric: rebuild, dimensions, bodies/components, mates, and exports pass;
- visual: multiple rendered views match the intended structure.

Exit code 0 alone is not proof.
