# Cross-observation calibration audit

The selector fits each candidate family on two of three observed fields and evaluates the omitted field. It aggregates pair fits by median and consumes only frozen fixture fields plus source record metadata. It never opens private truth or held-out targets, and actions are copied unchanged. Correction coefficients are clipped to +/-0.25 before aggregation to prevent unstable extrapolation.

| split | cross-fit RMSE | bootstrap 95% CI | paired delta CI vs fixed | paired delta CI vs risk-aware | fixed multiplicative | risk-aware ensemble | action unchanged | validity | selected families |
|---|---:|---|---|---|---:|---:|---|---|---|
| v3_002 | 0.0237917520 | [0.0150397330, 0.0335005503] | [-0.0222259060, -0.0107062041] | [-0.0211571309, -0.0095106080] | 0.0399363450 | 0.0388185641 | True | pair=1.0, program=1.0, action=1.0 | mixture=5, mixture_plus_bias=9, mixture_plus_base_correction=34 |
| v3_003 | 0.0217340856 | [0.0138016631, 0.0306689660] | [-0.0212692296, -0.0088812549] | [-0.0194840720, -0.0078444411] | 0.0366215584 | 0.0351307558 | True | pair=1.0, program=1.0, action=1.0 | mixture=14, mixture_plus_bias=8, mixture_plus_base_correction=26 |

## Reproduction

`python public_selector_replay.py`

Official score.py and verify.py run for both frozen splits with bootstrap 5000. The scorer is the only component that reports held-out RMSE.
