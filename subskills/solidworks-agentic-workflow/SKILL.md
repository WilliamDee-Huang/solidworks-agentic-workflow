---
name: solidworks-agentic-workflow
description: "Run long or multi-step SolidWorks CAD work as a recoverable, auditable agent workflow with a YAML job contract, copy-on-write source handling, one-heavy-application process guard, interactive-session COM probing, deterministic run folders, structured evidence, assembly acceptance checks, and visual review. Use when an agent must create or modify parts/assemblies repeatedly, run parameter studies, recover from COM/UI failures, work over SSH or scheduled tasks, preserve original CAD, or hand validated geometry to downstream CAE/CAM."
---

# SolidWorks Agentic Workflow

Turn an informal CAD request into a reproducible engineering run. Treat the LLM as an orchestrator that plans and checks work; use the SolidWorks API for geometry truth and record evidence for every accepted output.

## Workflow

1. Read the request and create `cad_job.yaml` from `examples/cad_job.example.yaml`.
2. Keep unknown values as `null` with `status: unknown`. Do not invent dimensions.
3. Put immutable requirements in `geometry.hard_locks`. Hard-lock values must not be `null`.
4. Validate and prepare an isolated run:

```powershell
python subskills\solidworks-agentic-workflow\scripts\run_workflow.py `
  subskills\solidworks-agentic-workflow\examples\cad_job.example.yaml `
  --run-root .\runs --prepare-only
```

5. Before launching CAD, run the process guard. Keep at most one SolidWorks instance and never run SolidWorks and Ansys/Mechanical together.
6. Copy source CAD into the run folder. For modify and assembly jobs, open only
   the mapped snapshots from `CAD_SOURCE_MAP_PATH`; never open an original for writing.
7. Execute one case at a time with root-skill helpers in `scripts/sw_*.py`. Check every COM return value and error code.
8. Rebuild, save native CAD, export an exchange format, then run `sw_review.run_review()`.
9. For assemblies, prove component count, resolved state, mate features, intended degrees of freedom, and absence of obvious gaps or overlap. Read `references/assembly-acceptance.md`.
10. Collect hashes, sizes, timestamps, previews, reports, and logs into the run ledger. Do not call a model successful because a process returned code 0 or a file merely exists.

## Execution Modes

- `create`: build new parametric parts or assemblies.
- `modify`: copy an existing native file, change named dimensions/features, rebuild, and verify that the intended values actually changed.
- `assembly`: create or repair real mates and validate assembly context entities.
- `batch`: expand a parameter table into sequential child runs. Do not open one SolidWorks instance per candidate in parallel.
- `handoff`: package accepted native CAD, STEP/Parasolid, previews, manifest, and evidence for CAE/CAM.

## Required Gates

Do not promote a run unless all applicable gates pass:

- source CAD was copied rather than overwritten;
- SolidWorks ran in an interactive Windows session;
- rebuild errors are zero;
- hard-lock dimensions match their tolerances;
- body count and component count match the contract;
- required mates exist and components are resolved;
- expected native and exchange files are fresh and non-empty;
- isometric/front/top/right previews are nonblank and visually coherent;
- an evidence manifest records checksums and acceptance status.

If downstream CAE is requested, close SolidWorks first. Regenerate named selections after geometry changes and simulate the full load-carrying assembly unless the contract explicitly defines a component-level study.

## Error Recovery

1. Capture the exact COM exception, method, inputs, selected entity count, active document, process/session IDs, and screenshot or preview.
2. Return to the earliest uncertain step. Change one variable at a time.
3. Use a minimal API probe before patching the production generator.
4. Retry only transient failures. Do not retry invalid geometry, missing templates, wrong feature names, or hard-lock mismatches unchanged.
5. Quarantine failed outputs under the run folder; do not mix them with accepted candidates.
6. Reopen from a clean copy when SolidWorks state is uncertain.

Read `references/error-recovery.md` for the failure taxonomy and `references/remote-windows.md` for SSH/scheduled-task execution.

## Scripts

- `scripts/job_contract.py`: validate YAML, fingerprint the request, and create deterministic run folders.
- `scripts/process_guard.py`: detect heavyweight CAD/CAE processes without terminating them.
- `scripts/run_workflow.py`: prepare a run, map copy-on-write source snapshots,
  inject portable adapter paths, invoke one Python CAD script, and collect evidence.
- `scripts/collect_evidence.py`: hash and inventory required outputs.
- `scripts/sw_interactive_probe.ps1`: prove that COM automation and SolidWorks share an interactive Windows session.

## Boundaries

- This skill does not replace engineering judgment, tolerance analysis, material allowables, FEA boundary-condition review, or manufacturing sign-off.
- A visual preview does not prove dimensional correctness; a dimension check does not prove the assembly is physically coherent. Require both.
- A STEP file is a derived artifact. Preserve native SolidWorks files and the exact manifest used to create them.
- Keep project-specific dimensions, materials, loads, and acceptance limits in the job YAML, not in this reusable skill.
