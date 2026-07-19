# Remote Windows Execution

SolidWorks COM is desktop automation. An SSH shell can reach the machine while still running outside the active interactive desktop session.

## Recommended Pattern

1. Transfer a versioned job package to an ASCII-only working directory.
2. Confirm that the target user has an active interactive Windows session.
3. Register a scheduled task with `Interactive` logon type and highest privileges for that user.
4. Run `scripts/sw_interactive_probe.ps1` through that task.
5. Accept the environment only when runner and SolidWorks session IDs match.
6. Start one candidate at a time and write all status to files that SSH can poll.
7. Close the document and any SolidWorks instance owned by the job before launching downstream CAE.

## PowerShell Transport

For paths or scripts containing non-ASCII text, transfer a real UTF-8 file. For short remote commands, UTF-16LE Base64 with `powershell.exe -EncodedCommand` avoids nested quoting failures.

## Process Discipline

- Never launch multiple SolidWorks windows for batch candidates.
- Never run SolidWorks and Ansys/Mechanical concurrently on a memory-constrained workstation.
- Reuse one verified instance only when the previous document was closed cleanly.
- Do not terminate an existing process automatically; report the blocking PID and let the operator decide.
- Treat modal dialogs as visible runtime state. Capture them rather than waiting indefinitely.

## Result Polling

Poll compact files such as `state.json`, probe JSON, and solver status. Do not infer success from a scheduled task's `LastTaskResult` alone. The authoritative evidence remains the CAD rebuild checks, outputs, and review report.
