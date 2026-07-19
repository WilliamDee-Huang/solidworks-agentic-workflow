# Portable CAD Agent Pattern

This repository is intentionally split into two layers:

1. **Reusable execution layer**: SolidWorks COM helpers, process guards, run
   isolation, artifact collection, visual review, MCP exposure, and recovery
   rules.
2. **Project contract layer**: a YAML file and a small CAD adapter that describe
   the user's part, assembly, parameters, source files, hard locks, and
   acceptance gates.

The second layer is where a project changes. The first layer should remain
stable across brackets, fixtures, housings, shafts, mechanisms, and parameter
studies.

## Why This Is an Agent Pattern

An LLM is useful for interpreting intent, choosing a modeling route, and
proposing parameter changes. It should not be treated as the geometry kernel or
as the only source of truth. The workflow makes the boundary explicit:

```mermaid
flowchart LR
    A[User brief] --> B[LLM planning]
    B --> C[cad_job.yaml]
    C --> D[Contract validation and fingerprint]
    D --> E[Isolated run folder]
    E --> F[CAD adapter]
    F --> G[SolidWorks session guard]
    G --> H[Rebuild and geometry checks]
    H --> I[Native and exchange exports]
    I --> J[Visual review and evidence]
    J --> K{Acceptance gates}
    K -->|pass| L[Downstream CAE/CAM/report]
    K -->|fail| M[Quarantine and recovery]
    M --> B
```

This is a closed loop because every run produces both artifacts and evidence.
The next LLM turn can inspect the evidence instead of guessing from a vague
success message.

## The Four Stable Interfaces

### 1. Design contract

`cad_job.yaml` records intent in a machine-readable form:

- `job`: create, modify, assembly, batch, or handoff;
- `source`: original CAD files and copy-on-write policy;
- `parameters`: known values, unknown values, units, and provenance;
- `geometry.hard_locks`: dimensions that must not drift;
- `assembly`: required components, mates, and intended degrees of freedom;
- `acceptance`: rebuild, body-count, interference, and visual gates;
- `outputs`: the files that must exist before the run can be accepted;
- `recovery`: retry and quarantine policy.

Use `value: null` with `status: unknown` for an input that is not known yet.
Do not silently replace an unknown engineering value with a convenient number.

### 2. CAD adapter

The adapter is project-owned and deliberately small. It consumes the contract
through `CAD_JOB_PATH` and writes only inside `CAD_RUN_DIR`. It may create a
new model, modify a copy of an original, or build an assembly, but it should
delegate connection, units, export, and review operations to the reusable
modules in `scripts/`.

The adapter is the only place that should contain project-specific feature
names, sketches, dimensions, or mate selections.

For modify and assembly jobs, the runner writes `source_map.json` and exposes
it as `CAD_SOURCE_MAP_PATH`. Adapters must open the mapped `snapshot` path, not
the original path stored in the contract. This turns copy-on-write from a
documentation promise into an explicit runtime interface.

### 3. Runtime guard

The runner enforces one heavy desktop application at a time, copies declared
sources before modification, records a contract fingerprint, and preserves
failed results in `quarantine/`. SolidWorks must be closed before a downstream
CAE or CAM process is launched.

### 4. Evidence gate

A file existing on disk is only the first gate. A useful acceptance record
should include:

- rebuild error count and warning list;
- solid-body/component count;
- hard-lock measurements and tolerances;
- mate and interference results when applicable;
- fresh STEP/Parasolid/native files;
- isometric, front, top, and right previews;
- exact errors and the recovery action taken.

## Migrating a One-Off Script

1. Run `scaffold_cad_project.py` to create a project-local contract and adapter.
2. Move input paths into `source.originals`; never overwrite those files.
3. Move dimensions and material choices into `parameters`.
4. Keep only SolidWorks-specific modeling operations in the adapter.
5. Add checks for the geometry that matters to the project.
6. Run in `prepare-only` mode first and inspect the generated snapshot.
7. Execute the CAD stage, inspect the four previews, and only then connect a
   downstream CAE/CAM adapter.

Example:

```powershell
python subskills\solidworks-agentic-workflow\scripts\scaffold_cad_project.py `
  --project-id motor-bracket-001 `
  --target .\motor-bracket-agent

python subskills\solidworks-agentic-workflow\scripts\job_contract.py `
  .\motor-bracket-agent\cad_job.yaml

python subskills\solidworks-agentic-workflow\scripts\run_workflow.py `
  .\motor-bracket-agent\cad_job.yaml `
  --run-root .\motor-bracket-agent\runs `
  --cad-script .\motor-bracket-agent\cad_adapter.py `
  --prepare-only
```

## What Is Deliberately Not Global

Material allowlists, stress limits, bearing fits, load cases, manufacturing
rules, modal targets, and project-specific topology rules belong in the
project contract or adapter. The skill can enforce that a value is declared
and checked; it should not invent the value for an unrelated machine.

That separation is what makes a CMG elastic support, a CNC fixture, and a
motor bracket use the same agent workflow without pretending that their
engineering assumptions are interchangeable.
