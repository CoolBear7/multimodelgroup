# Appendix candidate files and remaining gaps

## Directly suitable for an appendix

- `audits/SATURATION_AWARE_SELECTIVE_CALIBRATION_SPEC.md`
- `source/IMPROVEMENT_CASE_DIAGNOSIS_GATE.py`
- `audits/IMPROVEMENT_CASE_DIAGNOSIS_AUDIT.md`
- `results/IMPROVEMENT_CASE_DIAGNOSIS_RESULTS.json`
- `records/v3_002/`, `records/v3_003/`, and `records/b1/`
- `results/v3_002/`, `results/v3_003/`, and `results/b1/`
- `source/DOMINANCE_STAT_AUDIT.py`
- `audits/DOMINANCE_STAT_AUDIT.md`
- `results/DOMINANCE_STAT_AUDIT_RESULTS.json`
- `results/DOMINANCE_STAT_AUDIT_CASES.csv` and `results/DOMINANCE_STAT_AUDIT_EPISODES.csv`
- `public_fixtures/*.npz` with the matching metadata JSON and manifests
- `official_tools/score_v3_002.py`, `official_tools/verify_v3_002.py`, `official_tools/score_v3_003.py`, and `official_tools/verify_v3_003.py`
- `smoke/*/score.stdout.txt` and `smoke/*/verify.stdout.txt`
- `checks/path_private_scan.py` and its PASS output

## Gaps before a standalone public release

1. The selector source resolves the handoff tree and source records through the repository layout. A portable relative-path runner is needed.
2. Official endpoint scoring needs evaluator truth arrays. They are intentionally omitted here because this draft is public-only. A release needs either an authorized evaluator environment or a documented score service boundary.
3. `INDEPENDENT_SEED_RECHECK.py` currently references conformal-gate result directories. It needs a saturation-gate path variant before being used as an independent seed check for this method.
4. The smoke uses bootstrap 100 for speed. The frozen official reports use their declared bootstrap budgets. A release should retain both the fast smoke and the full-budget logs.
