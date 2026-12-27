# Conformal fusion gate robustness sweep

Pre-declared grid: q_slack in {1.05, 1.10, 1.20} and min_coverage in {2/3, 1.0}. The selector reads frozen public fixture fields and source-record parameters only. No private truth or held-out target is used for policy selection.

Official score.py and verify.py were rerun for every grid point on v3_002, v3_003, and b1. Paired deltas are gate program RMSE minus cross025 program RMSE, with bootstrap 95% paired CIs.

| q_slack | min_coverage | v3_002 paired CI vs cross025 | v3_003 paired CI vs cross025 | b1 paired CI vs cross025 | point deltas (v3_002, v3_003, b1) | all blocks same direction | gate counts (v3_002; v3_003; b1) |
|---:|---:|---|---|---|---|---|---|
| 1.05 | 0.666667 | [-0.0079761196, 0.0000000000] | [-0.0071986795, 0.0000000000] | [-0.0134291647, 0.0000000000] | -0.0036037789, -0.0028747756, -0.0044763882 | True (lower_rmse_than_cross025) | v3_002={'cross025': 45, 'limit05': 3, 'uncertainty': 0}; v3_003={'cross025': 46, 'limit05': 2, 'uncertainty': 0}; b1={'cross025': 15, 'limit05': 1, 'uncertainty': 0} |
| 1.05 | 1 | [-0.0079761196, 0.0000000000] | [-0.0071986795, 0.0000000000] | [-0.0134291647, 0.0000000000] | -0.0036037789, -0.0028747756, -0.0044763882 | True (lower_rmse_than_cross025) | v3_002={'cross025': 45, 'limit05': 3, 'uncertainty': 0}; v3_003={'cross025': 46, 'limit05': 2, 'uncertainty': 0}; b1={'cross025': 15, 'limit05': 1, 'uncertainty': 0} |
| 1.10 | 0.666667 | [-0.0079761196, 0.0000000000] | [-0.0071986795, 0.0000000000] | [-0.0134291647, 0.0000000000] | -0.0036037789, -0.0028747756, -0.0044763882 | True (lower_rmse_than_cross025) | v3_002={'cross025': 45, 'limit05': 3, 'uncertainty': 0}; v3_003={'cross025': 46, 'limit05': 2, 'uncertainty': 0}; b1={'cross025': 15, 'limit05': 1, 'uncertainty': 0} |
| 1.10 | 1 | [-0.0079761196, 0.0000000000] | [-0.0071986795, 0.0000000000] | [-0.0134291647, 0.0000000000] | -0.0036037789, -0.0028747756, -0.0044763882 | True (lower_rmse_than_cross025) | v3_002={'cross025': 45, 'limit05': 3, 'uncertainty': 0}; v3_003={'cross025': 46, 'limit05': 2, 'uncertainty': 0}; b1={'cross025': 15, 'limit05': 1, 'uncertainty': 0} |
| 1.20 | 0.666667 | [-0.0079761196, 0.0000000000] | [-0.0071986795, 0.0000000000] | [-0.0134291647, 0.0000000000] | -0.0036037789, -0.0028747756, -0.0044763882 | True (lower_rmse_than_cross025) | v3_002={'cross025': 45, 'limit05': 3, 'uncertainty': 0}; v3_003={'cross025': 46, 'limit05': 2, 'uncertainty': 0}; b1={'cross025': 15, 'limit05': 1, 'uncertainty': 0} |
| 1.20 | 1 | [-0.0079761196, 0.0000000000] | [-0.0071986795, 0.0000000000] | [-0.0134291647, 0.0000000000] | -0.0036037789, -0.0028747756, -0.0044763882 | True (lower_rmse_than_cross025) | v3_002={'cross025': 45, 'limit05': 3, 'uncertainty': 0}; v3_003={'cross025': 46, 'limit05': 2, 'uncertainty': 0}; b1={'cross025': 15, 'limit05': 1, 'uncertainty': 0} |

All validity flags and full per-block details are in `GATE_ROBUSTNESS_SWEEP_RESULTS.json`.

The archived robustness sweep used evaluator-side handoff inputs and is not a
portable command in this repository. From the repository root, run the public
fixture-only replay instead.

`python .\repro\public_selector_replay.py --output .\replay_output`
