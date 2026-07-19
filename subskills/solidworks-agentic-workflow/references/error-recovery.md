# Error Recovery

## Failure Classes

| Class | Examples | Retry Policy |
|---|---|---|
| Environment | COM not registered, missing template, wrong Windows session | Fix environment, then rerun the probe |
| Transient COM | busy application, RPC retry later, temporary modal dialog | Capture state, retry once |
| Selection | wrong entity type, count, mark, or coordinate | Log the selection set and repair the selector |
| Geometry | self-intersection, zero thickness, failed merge, unexpected multibody | Change geometry; never retry unchanged |
| Feature tree | wrong localized name, suppressed parent, stale dimension | Probe real features/parameters and rebuild from a clean copy |
| Assembly | unresolved component, wrong context entity, mate error | Resolve, remap with `GetCorresponding`, recreate the mate |
| Export | stale output, SaveAs error, zero-size file | Check error code and timestamp; do not accept file existence alone |
| Visual | blank preview, missing component, gap, overlap | Fix view or geometry and regenerate every required view |

## Evidence to Capture

- full exception type and message;
- COM method and arguments;
- SolidWorks version, process ID, and Windows session ID;
- active document title/path/type;
- selected entity count, type, mark, and coordinates;
- feature name/type/error/suppression state;
- body/component/mate counts;
- output path, size, timestamp, and checksum;
- screenshot or nonblank preview.

## Recovery Loop

1. Stop at the first uncertain operation.
2. Preserve the failed run and copy the source again.
3. Reproduce with the smallest API probe.
4. Verify the API signature in official help or the local SDK.
5. Change one variable.
6. Rebuild and rerun all affected acceptance gates.
7. Record the confirmed lesson in a reference file or reusable helper.

Do not silently skip a failing feature, accept an older export, or report success from a process exit code.
