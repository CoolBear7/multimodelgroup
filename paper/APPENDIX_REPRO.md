# Appendix candidate: reproducibility and algorithm details

## Selector algorithm

For each episode, the action record is frozen before post-measurement calibration. The selector reads one public fixture containing three observed fields, K fields, S fields, base fields, observation indices, and source-record metadata.

1. Compute `w = (1 + 2*d/(mean(d)+1e-8)) * (1 + 0.25*m/(mean(m)+1e-8))`, with `d = abs(K-S)` and `m = abs(base)`.
2. For each family `mixture`, `mixture_plus_bias`, and `mixture_plus_base_correction`, fit correction parameters on two fields and evaluate the omitted field. Alpha is clipped to `[0,1]`. Corrections are clipped to `[-0.25,0.25]`.
3. Select the minimum mean omitted-field RMSE using frozen family order for exact ties. Aggregate the three pair-fit parameters by coordinate-wise median.
4. Construct the relaxed `[-0.50,0.50]` candidate only for negative lower-bound base corrections with matching sign. Admit it only when all public fold errors are no larger, mean gain exceeds one standard error, and the worst fold improves.
5. Otherwise retain the default clamp. The action sequence is copied unchanged.

This is conditional LOO over correction parameters because source K/S/base fields and source-record parameters are fixed. It is an observed-fold safety heuristic and has no hidden-target coverage guarantee.

## Public replay

From an unpacked public bundle run:

```bash
python public_selector_replay.py --output clean_output
```

The replay reports selector decisions and switch counts for `v3_002`, `v3_003`, and `b1`. The public bundle intentionally omits private evaluator arrays. `endpoint_rmse.status` is therefore `requires_private_evaluator_data`, and the replay does not rerun the official endpoint scorer.

## Official endpoint scoring

The reported RMSE and action intervals were generated in the private handoff evaluator with `score.py` and `verify.py`, using 5,000 episode-level bootstrap resamples. The public archive keeps historical score logs and selector records for audit.
