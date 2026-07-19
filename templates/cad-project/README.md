# CAD Agent Project Template

This folder is a small, runnable starting point for a new SolidWorks Agent
project. It contains a project contract and a demo adapter. The adapter creates
a cylinder so that the workflow can be tested before project geometry is added.

## Start

From the repository root:

```powershell
python subskills\solidworks-agentic-workflow\scripts\scaffold_cad_project.py `
  --project-id my-part-001 `
  --target .\my-part-agent

python subskills\solidworks-agentic-workflow\scripts\run_workflow.py `
  .\my-part-agent\cad_job.yaml `
  --run-root .\my-part-agent\runs `
  --cad-script .\my-part-agent\cad_adapter.py `
  --prepare-only
```

After the contract is edited and SolidWorks is available, remove
`--prepare-only` to execute the adapter. Replace `build_demo_cylinder()` with
the project's own feature sequence, while keeping the contract, run directory,
and evidence behavior.

The runner injects `SOLIDWORKS_AGENTIC_WORKFLOW_ROOT` automatically, so the
generated project does not bake a machine-specific absolute path into its
adapter. It also injects `CAD_SOURCE_MAP_PATH`; modify and assembly adapters
must open the `snapshot` paths from that map rather than `source.originals`.

## Project-specific work

- Put source CAD files in `source.originals`, use `copy-on-write`, and open them
  through `_source_snapshot()` inside the adapter.
- Put engineering inputs in `parameters`, including `status: unknown` when a
  value is not confirmed yet.
- Put non-negotiable dimensions in `geometry.hard_locks`.
- Add body-count, rebuild, mate, interference, and visual checks that match the
  part or assembly.
- Keep CAE or CAM calls downstream of the CAD export and close SolidWorks
  before launching another heavyweight desktop application.

The template is intentionally generic. It does not encode assumptions from a
particular machine, material, bearing, or load case.
