# Calibration candidate ablation

Eligibility is fixed across all candidate sets. Every run uses the cross025 maximum LOO error as radius, at least 2/3 coverage, q-slack 1.10, and cross025 fallback. Only the set of candidates allowed after eligibility differs. Selection reads frozen public fixture fields and source-record parameters only.

| candidate set | block | gate RMSE | cross025 RMSE | delta CI vs cross025 | delta CI vs fixed | gate counts | validity | action unchanged |
|---|---|---:|---:|---|---|---|---|---|
| cross025_limit05 | v3_002 | 0.0201879731 | 0.0237917520 | [-0.0079761196, 0.0000000000] | [-0.0290644487, -0.0120681836] | {'cross025': 45, 'limit05': 3, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| cross025_limit05 | v3_003 | 0.0188593100 | 0.0217340856 | [-0.0071986795, 0.0000000000] | [-0.0270991539, -0.0097051541] | {'cross025': 46, 'limit05': 2, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| cross025_limit05 | b1 | 0.0266608713 | 0.0311372596 | [-0.0134291647, 0.0000000000] | [-0.0406588154, -0.0013752495] | {'cross025': 15, 'limit05': 1, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| cross025_uncertainty | v3_002 | 0.0217474378 | 0.0237917520 | [-0.0065207360, 0.0012541534] | [-0.0269300925, -0.0111955446] | {'cross025': 45, 'limit05': 0, 'uncertainty': 3} | pair=1.0, program=1.0, action=1.0 | True |
| cross025_uncertainty | v3_003 | 0.0188755699 | 0.0217340856 | [-0.0071662276, 0.0000000000] | [-0.0270502414, -0.0096892344] | {'cross025': 46, 'limit05': 0, 'uncertainty': 2} | pair=1.0, program=1.0, action=1.0 | True |
| cross025_uncertainty | b1 | 0.0266608713 | 0.0311372596 | [-0.0134291647, 0.0000000000] | [-0.0406588154, -0.0013752495] | {'cross025': 15, 'limit05': 0, 'uncertainty': 1} | pair=1.0, program=1.0, action=1.0 | True |
| all_three | v3_002 | 0.0201879731 | 0.0237917520 | [-0.0079761196, 0.0000000000] | [-0.0290644487, -0.0120681836] | {'cross025': 45, 'limit05': 3, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| all_three | v3_003 | 0.0188593100 | 0.0217340856 | [-0.0071986795, 0.0000000000] | [-0.0270991539, -0.0097051541] | {'cross025': 46, 'limit05': 2, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| all_three | b1 | 0.0266608713 | 0.0311372596 | [-0.0134291647, 0.0000000000] | [-0.0406588154, -0.0013752495] | {'cross025': 15, 'limit05': 1, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |

Direct paired ablation comparisons

| comparison | block | delta | paired 95% CI |
|---|---|---:|---|
| all_three - cross025_limit05 | v3_002 | 0.0000000000 | [0.0000000000, 0.0000000000] |
| all_three - cross025_limit05 | v3_003 | 0.0000000000 | [0.0000000000, 0.0000000000] |
| all_three - cross025_limit05 | b1 | 0.0000000000 | [0.0000000000, 0.0000000000] |
| cross025_uncertainty - cross025_limit05 | v3_002 | 0.0015594647 | [-0.0000380533, 0.0047164473] |
| cross025_uncertainty - cross025_limit05 | v3_003 | 0.0000162600 | [-0.0000002040, 0.0000489838] |
| cross025_uncertainty - cross025_limit05 | b1 | 0.0000000000 | [0.0000000000, 0.0000000000] |

Interpretation

All-three and cross025+limit05 match exactly in every block, including records and gate counts. Uncertainty is therefore redundant as an addition when limit05 is present. The cross025+uncertainty set excludes limit05 and selects uncertainty on 3, 2, and 1 records in v3_002, v3_003, and b1, respectively, so uncertainty should not be described as a replacement for limit05. Full per-record eligibility and score/verify outputs are in `CALIBRATION_CANDIDATE_ABLATION_RESULTS.json` and `CALIBRATION_CANDIDATE_ABLATION_OUTPUT/`.

Reproduction

The archived ablation run used evaluator-side handoff inputs and is not a
portable command in this repository. From the repository root, run the public
fixture-only replay instead.

`python .\repro\public_selector_replay.py --output .\replay_output`
