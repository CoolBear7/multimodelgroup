# Saturation-aware selective calibration

## Method

The method is a public-only, post-measurement safety gate. The selected action
is copied from the frozen source record and is never re-optimized.

1. Run the existing cross-observation leave-one-out calibrator with correction
   clamp `[-0.25, 0.25]`.
2. Run the same public-only calibrator with a relaxed clamp `[-0.50, 0.50]`.
3. Consider the relaxed candidate only when the selected family is
   `mixture_plus_base_correction`, the `[-0.25]` lower bound is active, and the
   relaxed correction has the same negative sign.
4. For each of the three observed fields, compare the public leave-one-out
   RMSEs. Switch only when every relaxed-fold error is no larger than the
   corresponding fixed-clamp error, the mean improvement exceeds one standard
   error of the relaxed-fold errors, and the maximum-fold error also improves.
5. Otherwise retain the fixed-clamp program.

The gate reads only the materialized public fixture and source-record
parameters. It never opens private truth or held-out targets. The scorer reads
private arrays only after records are written, for endpoint reporting.

## Official results

| block | switch count | selective RMSE | cross025 RMSE | fixed multiplicative RMSE | validity | action unchanged |
|---|---:|---:|---:|---:|---|---|
| v3_002 | 3/48 | 0.0201879731 | 0.0237917520 | 0.0399363450 | 1/1/1 | true |
| v3_003 | 2/48 | 0.0188593100 | 0.0217340856 | 0.0366215584 | 1/1/1 | true |
| b1 | 1/16 | 0.0266608713 | 0.0311372596 | 0.0453987070 | 1/1/1 | true |

The notation `1/1/1` is valid pair / valid program / valid action.

The selected records are v3_002 `test_005`, `test_029`, and `test_047`,
v3_003 `test_005` and `test_009`, and b1 `test_005`. The b1 `test_005` case
duplicates the v3_002 `test_005` fixture in the compatibility block.

## Statistical boundary

At the episode level, the gate versus cross025 has strict improvement / tie /
worsening counts of `3/45/0`, `2/46/0`, and `1/15/0` for v3_002, v3_003, and
b1. The paired bootstrap intervals therefore have an upper endpoint of zero
because most episode differences are exact ties. Independent 100k-bootstrap
and sign-flip checks do not support a claim of statistically significant
superiority over cross025 on each block. After removing the duplicated b1
compatibility rows, the pooled 96-episode audit gives `5 wins / 91 ties / 0
losses`, mean delta `-0.003239277`, and paired bootstrap CI
`[-0.006304088, -0.000724564]`.

Relative to fixed multiplicative fusion, all three block intervals are strictly
negative. This is the primary bounded claim. The selective gate is a sparse,
zero-regression correction for bound-saturated episodes, rather than evidence
of broad action-value or model-family superiority.

## Reproduction

The archived audit scripts use evaluator-side handoff inputs and are not the
portable entry point for this repository. From the repository root, run the
public fixture-only replay instead.

```powershell
python .\repro\public_selector_replay.py --output .\replay_output
```

Official `score.py` and `verify.py` pass for v3_002, v3_003, and b1. The
source implementation and detailed records are in
`IMPROVEMENT_CASE_DIAGNOSIS_GATE.py` and
`IMPROVEMENT_CASE_DIAGNOSIS_OUTPUT`.
