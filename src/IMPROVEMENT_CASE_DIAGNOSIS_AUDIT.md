# Improvement case diagnosis audit

## Public-only gate

The diagnosis gate reads the frozen public fixture and source-record model
parameters. It does not open private truth, held-out target fields, or scorer
arrays during selection. It switches to `limit05` only for a negative
`mixture_plus_base_correction` correction that is saturated at the cross025
bound, has the same-sign higher-limit correction, and passes public LOO mean
and maximum-error checks.

## Official scorer results

| block | switch count | program RMSE | action RMSE | paired delta vs cross025 | improved / tied / worsened | paired delta vs fixed | improved / tied / worsened | validity | action unchanged |
|---|---:|---:|---:|---|---|---|---|---|---|
| v3_002 | 3 / 48 | 0.0201879731 | 0.0381907334 | [-0.0081087610, 0.0000000000] | 3 / 45 / 0 | [-0.0289236474, -0.0119509221] | 44 / 2 / 2 | pair=1, program=1, action=1 | true |
| v3_003 | 2 / 48 | 0.0188593100 | 0.0405017265 | [-0.0071986795, 0.0000000000] | 2 / 46 / 0 | [-0.0273352537, -0.0096473551] | 35 / 6 / 7 | pair=1, program=1, action=1 | true |
| b1 | 1 / 16 | 0.0266608713 | 0.0373715270 | [-0.0134291647, 0.0000000000] | 1 / 15 / 0 | [-0.0408563268, -0.0013712188] | 14 / 2 / 0 | pair=1, program=1, action=1 | true |

The paired intervals are bootstrap 95% CIs of gate program RMSE minus the
named comparator. Counts use the same episode IDs and a tolerance of 1e-12.
The values match the existing public one-SE selector scorer outputs. The
threshold cross-block experiment remains unchanged and has zero paired delta
against the fixed 1.10/2-of-3 gate because its decisions are identical.

## Validation commands

The archived scorer run used evaluator-side handoff inputs and is not a
portable command in this repository. From the repository root, run the public
fixture-only replay instead.

```powershell
python .\repro\public_selector_replay.py --output .\replay_output
```

The historical scorer and verifier subprocesses passed for all three blocks
with pair, program, and action validity equal to 1. Their evaluator-side input
arrays are not included in this public repository.

## Artifacts

- `IMPROVEMENT_CASE_DIAGNOSIS_GATE.py`
- `IMPROVEMENT_CASE_DIAGNOSIS_REPORT.md`
- `IMPROVEMENT_CASE_DIAGNOSIS_RESULTS.json`
- `IMPROVEMENT_CASE_DIAGNOSIS_OUTPUT\v3_002\`
- `IMPROVEMENT_CASE_DIAGNOSIS_OUTPUT\v3_003\`
- `IMPROVEMENT_CASE_DIAGNOSIS_OUTPUT\b1\`
