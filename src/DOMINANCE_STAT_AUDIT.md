# Conformal gate dominance statistical audit

This audit recomputes paired episode-level dominance from the official `case_metrics.csv` files. Gate wins mean lower `program_rmse`. Ties use an absolute tolerance of 1e-10. The exact sign test uses only win/loss directions, while the paired sign-flip permutation test uses the observed delta magnitudes.

## Per-block results

| block | comparator | n | gate wins | ties | gate losses | mean delta | bootstrap 95% CI | sign p | permutation p |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| v3_002 | cross025 | 48 | 3 | 45 | 0 | -0.003603779 | [-0.008152630, 0.000000000] | 0.25 | 0.25 |
| v3_002 | limit05 | 48 | 1 | 47 | 0 | -0.000149013 | [-0.000447039, 0.000000000] | 1 | 1 |
| v3_002 | uncertainty | 48 | 25 | 3 | 20 | -0.002883096 | [-0.006515350, -0.000670072] | 0.551484 | 0.00295499 |
| v3_002 | fixed | 48 | 44 | 2 | 2 | -0.019748372 | [-0.029067002, -0.011949190] | 3.07523e-11 | 4.99998e-06 |
| v3_003 | cross025 | 48 | 2 | 46 | 0 | -0.002874776 | [-0.007198679, 0.000000000] | 0.5 | 0.5 |
| v3_003 | limit05 | 48 | 0 | 48 | 0 | 0.000000000 | [0.000000000, 0.000000000] | 1 | 1 |
| v3_003 | uncertainty | 48 | 28 | 3 | 17 | -0.001391188 | [-0.002847378, -0.000109921] | 0.135156 | 0.0513597 |
| v3_003 | fixed | 48 | 35 | 6 | 7 | -0.017762248 | [-0.027216140, -0.009671024] | 1.50972e-05 | 4.99998e-06 |
| b1 | cross025 | 16 | 1 | 15 | 0 | -0.004476388 | [-0.013429165, 0.000000000] | 1 | 1 |
| b1 | limit05 | 16 | 0 | 16 | 0 | 0.000000000 | [0.000000000, 0.000000000] | 1 | 1 |
| b1 | uncertainty | 16 | 7 | 3 | 6 | -0.000540737 | [-0.001596969, 0.000247185] | 1 | 0.394043 |
| b1 | fixed | 16 | 14 | 2 | 0 | -0.018737836 | [-0.041074754, -0.001403198] | 0.00012207 | 0.00012207 |

## Selection diagnostics

### v3_002

- Selected candidate counts {'cross025': 45, 'limit05': 3}
- Records 48 with 48 unique episode IDs
- Fixture rows 48 with 48 unique IDs and 0 duplicate row hashes
- Fixture metadata says `contains_private_truth=false` True
- Record and fixture ID sets equal True
- Selection consistency checks pass True
- Actions unchanged True
- `round3_raw` nested detail exact True, full round3 exact True
- Runner leakage/action flags pass True
- Eligible-count distribution {'3': 47, '1': 1}
- Chosen q_max range/mean [0.012181548596390116, 0.13825714318774823] / 0.068115147
- Chosen LOO-mean range [0.011847726180224694, 0.12616659683001738]
- Chosen coverage range/mean [1.0, 1.0] / 1.000000

### v3_003

- Selected candidate counts {'cross025': 46, 'limit05': 2}
- Records 48 with 48 unique episode IDs
- Fixture rows 48 with 48 unique IDs and 0 duplicate row hashes
- Fixture metadata says `contains_private_truth=false` True
- Record and fixture ID sets equal True
- Selection consistency checks pass True
- Actions unchanged True
- `round3_raw` nested detail exact True, full round3 exact True
- Runner leakage/action flags pass True
- Eligible-count distribution {'3': 48}
- Chosen q_max range/mean [0.01181007657125281, 0.17122417036984136] / 0.069800335
- Chosen LOO-mean range [0.011786728545623536, 0.13078998170627187]
- Chosen coverage range/mean [1.0, 1.0] / 1.000000

### b1

- Selected candidate counts {'cross025': 15, 'limit05': 1}
- Records 16 with 16 unique episode IDs
- Fixture rows 16 with 16 unique IDs and 0 duplicate row hashes
- Fixture metadata says `contains_private_truth=false` True
- Record and fixture ID sets equal True
- Selection consistency checks pass True
- Actions unchanged True
- `round3_raw` nested detail exact True, full round3 exact True
- Runner leakage/action flags pass True
- Eligible-count distribution {'3': 16}
- Chosen q_max range/mean [0.015921077090292897, 0.13825714318774823] / 0.076269180
- Chosen LOO-mean range [0.015817133146028763, 0.12616659683001738]
- Chosen coverage range/mean [1.0, 1.0] / 1.000000

## Cross-block duplication

The b1 block repeats v3_002 test_001 through test_016 at the fixture-row level. Those rows are retained in per-block statistics and excluded from the pooled unique summary. v3_003 reuses episode labels but its fixture rows are distinct.

| blocks | episode ID overlap | exact fixture duplicates |
|---|---:|---:|
| v3_002 / v3_003 | 48 | 0 |
| v3_002 / b1 | 16 | 16 |
| v3_003 / b1 | 16 | 0 |

## Pooled unique summary

| comparator | n | gate wins | ties | gate losses | mean delta | bootstrap 95% CI | sign p | permutation p |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| cross025 | 96 | 5 | 91 | 0 | -0.003239277 | [-0.006304088, -0.000724564] | 0.0625 | 0.0625 |
| fixed | 96 | 79 | 8 | 9 | -0.018755310 | [-0.025194972, -0.012967961] | 4.15244e-15 | 4.99998e-06 |
| limit05 | 96 | 1 | 95 | 0 | -0.000074507 | [-0.000223520, 0.000000000] | 1 | 1 |
| uncertainty | 96 | 53 | 6 | 37 | -0.002137142 | [-0.004109540, -0.000754840] | 0.113344 | 0.000479998 |

## Leakage conclusion

The gate and candidate selectors consume frozen fixture arrays and source-record parameters. Selection records carry `private_data_read_during_policy=false`, `heldout_target_used_for_selection=false`, `fixture_only_selector=true`, and `action_frozen=true` for every episode. The official scorer accesses private test arrays after selection to report held-out endpoint metrics. That scorer access is not part of policy selection.

Reproduction command

`python DOMINANCE_STAT_AUDIT.py`
