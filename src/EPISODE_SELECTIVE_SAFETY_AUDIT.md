# Episode selective safety gate

This public-only exploration uses the cross025 leave-one-observation-out (LOO) error vector as a safety bound. A candidate is eligible only when every LOO error is no larger than the corresponding cross025 error and at least k folds are strictly lower. Ties and failed gates fall back to cross025. No private truth or held-out target is read by the selector.

Paired intervals are 20,000 episode-bootstrap draws of method-minus-cross025 program RMSE. Adoption rate is the fraction of episodes switched away from cross025.

| variant | block | RMSE | paired CI vs cross025 | improved/tied/worsened | adoption | gate counts | validity | action unchanged |
|---|---|---:|---|---|---:|---|---|---|
| 2of3 | v3_002 | 0.0201879731 | [-0.0080801672, 0.0000000000] | 3/45/0 | 3/48 (0.0625) | {'cross025': 45, 'limit05': 3, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| 2of3 | v3_003 | 0.0188593100 | [-0.0071986795, 0.0000000000] | 2/46/0 | 2/48 (0.0417) | {'cross025': 46, 'limit05': 2, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| 2of3 | b1 | 0.0266608713 | [-0.0134291647, 0.0000000000] | 1/15/0 | 1/16 (0.0625) | {'cross025': 15, 'limit05': 1, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| 3of3 | v3_002 | 0.0201879731 | [-0.0080801672, 0.0000000000] | 3/45/0 | 3/48 (0.0625) | {'cross025': 45, 'limit05': 3, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| 3of3 | v3_003 | 0.0188593100 | [-0.0071986795, 0.0000000000] | 2/46/0 | 2/48 (0.0417) | {'cross025': 46, 'limit05': 2, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |
| 3of3 | b1 | 0.0266608713 | [-0.0134291647, 0.0000000000] | 1/15/0 | 1/16 (0.0625) | {'cross025': 15, 'limit05': 1, 'uncertainty': 0} | pair=1.0, program=1.0, action=1.0 | True |

## Reproduction

The archived safety sweep used evaluator-side handoff inputs and is not a
portable command in this repository. From the repository root, run the public
fixture-only replay instead.

`python .\repro\public_selector_replay.py --output .\replay_output`

Each variant/block invokes the frozen official score.py and verify.py. Outputs are isolated under EPISODE_SELECTIVE_SAFETY_RECORDS, EPISODE_SELECTIVE_SAFETY_RESULTS, and EPISODE_SELECTIVE_SAFETY_DETAILS. No paper or presentation file is modified.
