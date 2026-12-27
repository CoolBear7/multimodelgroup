# Independent seed recheck

Bootstrap replicates per seed: 100000. Seeds: [17, 20261226, 424242, 8675309, 1000003].
All CIs are percentile bootstrap CIs over episode-level `program_rmse`. Paired deltas are gate minus comparator. Sign-flip p-values test whether the gate is better (negative delta) under a paired null.

## v3_002 (n=48)

| comparison | mean delta | strict better | tie | strict worse | bootstrap 95% envelope | exact-zero upper CIs | sign-flip p (better) |
|---|---:|---:|---:|---:|---|---:|---:|
| gate vs cross025 | -0.003603779 | 3 | 45 | 0 | [-0.008152630, 0.000000000] | 5/5 | 0.125000 (exact_sign_flip_nonzero) |
| gate vs fixed | -0.019748372 | 44 | 2 | 2 | [-0.029021763, -0.011890184] | 0/5 | 0.000005 (MonteCarlo_sign_flip_200000) |

For gate vs cross025, the all-zero-draw mass implied by exact ties is 0.0451462. A 97.5th percentile of exactly 0 therefore reflects a boundary caused by ties and finite episode count, not a positive margin.

## v3_003 (n=48)

| comparison | mean delta | strict better | tie | strict worse | bootstrap 95% envelope | exact-zero upper CIs | sign-flip p (better) |
|---|---:|---:|---:|---:|---|---:|---:|
| gate vs cross025 | -0.002874776 | 2 | 46 | 0 | [-0.007198679, 0.000000000] | 5/5 | 0.250000 (exact_sign_flip_nonzero) |
| gate vs fixed | -0.017762248 | 35 | 6 | 7 | [-0.027382670, -0.009688241] | 0/5 | 0.000010 (MonteCarlo_sign_flip_200000) |

For gate vs cross025, the all-zero-draw mass implied by exact ties is 0.129657. A 97.5th percentile of exactly 0 therefore reflects a boundary caused by ties and finite episode count, not a positive margin.

## b1 (n=16)

| comparison | mean delta | strict better | tie | strict worse | bootstrap 95% envelope | exact-zero upper CIs | sign-flip p (better) |
|---|---:|---:|---:|---:|---|---:|---:|
| gate vs cross025 | -0.004476388 | 1 | 15 | 0 | [-0.013429165, 0.000000000] | 5/5 | 0.500000 (exact_sign_flip_nonzero) |
| gate vs fixed | -0.018737836 | 14 | 2 | 0 | [-0.041156387, -0.001386454] | 0/5 | 0.000061 (exact_sign_flip_nonzero) |

For gate vs cross025, the all-zero-draw mass implied by exact ties is 0.356074. A 97.5th percentile of exactly 0 therefore reflects a boundary caused by ties and finite episode count, not a positive margin.
