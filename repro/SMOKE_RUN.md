# Smoke commands

The portable smoke test runs from an empty working directory. The wrapper
resolves its source records and public fixtures relative to its own file, so no
repository-specific working directory is required.

Run this block from the repository root.

```powershell
$bundle = (Resolve-Path .\repro)
$clean = Join-Path $env:TEMP ("saturation_gate_smoke_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $clean | Out-Null
Push-Location $clean
try {
    python "$bundle\public_selector_replay.py" --output .\replay_output > .\replay.stdout.txt
} finally {
    Pop-Location
}
```

Captured command output is in `smoke/public_selector_replay.stdout.txt` and the
machine-readable result is in `smoke/public_selector_replay_report.json`.

Result of the captured run

- exit code `0`
- `v3_002` replayed 48 records and switched 3 rows to `limit05`
- `v3_003` replayed 48 records and switched 2 rows to `limit05`
- `b1` replayed 16 records and switched 1 row to `limit05`
- `endpoint_rmse.status` is `requires_private_evaluator_data`
- `endpoint_rmse.value` is `null`
- `scorer_run` is `false`

The historical official score and verify logs remain under `smoke/{block}/`.
They were produced with the private handoff evaluator arrays before this public
bundle was assembled. Those arrays are absent here, so the portable smoke does
not claim endpoint RMSE and does not run a private scorer.
