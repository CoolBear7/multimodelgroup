# Saturation-aware gate reproduction bundle draft

This directory is an appendix-oriented draft for the public-only saturation-aware selective calibration gate. It is a copy assembled from the frozen source records, public fixtures, gate outputs, audits, and official verifier/scorer code. Existing delivery artifacts were not modified.

## 组员最快复现路径

如果你是第一次拿到这个包，只需要从外部 appendix 的 `START_HERE.md` 开始。进入本目录后，运行下面两条命令就能完成公开 selector replay。

```powershell
$bundle = (Resolve-Path .\SATURATION_GATE_REPRO_BUNDLE_DRAFT)
python "$bundle\public_selector_replay.py" --output .\replay_output
```

成功时退出码为 `0`，三个冻结块分别得到 48、48、16 条记录，选择性切换分别为 3、2、1。`endpoint_rmse.status = requires_private_evaluator_data` 是公开包的预期状态，因为 evaluator-side 数组不随包发布。
## 我们做了什么

这是一个多模态科学循环的公开 selector replay。模型先根据公开观测选择动作，动作冻结后再修订可执行程序。我们用公开重复观测做 leave-one-out 内部验证，默认保持固定 clamp，只有安全检查全部通过的边界 episode 才放宽修正。公开包能复现这条 selector 决策链和切换次数。

## Included

- `public_selector_replay.py` is the portable public selector replay wrapper. It resolves inputs relative to the bundle and does not depend on the original handoff tree.
- `source/IMPROVEMENT_CASE_DIAGNOSIS_GATE.py` documents the selector implementation. Its support calibrators are copied beside it.
- `public_fixtures/` contains the three fixture arrays used by selection. The arrays have only `observed`, `k_fields`, `s_fields`, `base_fields`, indices, and metadata keys. No evaluator truth arrays are included.
- `source_records/` contains the frozen source policy records for v3_002, v3_003, and the b1 compatibility block.
- `records/` and `results/` contain the selected gate records and endpoint result summaries.
- `audits/` contains the specification, gate audit, dominance audit, and related calibration audit summaries.
- `official_tools/` contains copies of the v3_002 and v3_003 `score.py` and `verify.py` implementations.
- `smoke/` contains the portable selector replay smoke result and the historical official score/verify smoke logs. The evaluator arrays used by the historical smoke are intentionally absent from this draft.
- `checks/path_private_scan.py` checks paths, fixture key allow-lists, record counts, leakage flags, and smoke PASS markers.
- `SHA256SUMS.txt` contains SHA-256 hashes for every other file in this directory.

## Public selector replay

Run this command from the bundle directory. The output directory may be outside the bundle, and the same command also works when the script is invoked by path from another working directory.

```powershell
python public_selector_replay.py --output ..\saturation_gate_replay_output
```

For a clean-directory check, create an empty directory, set `$bundle` to the unpacked bundle directory, and run

```powershell
$bundle = (Resolve-Path .\SATURATION_GATE_REPRO_BUNDLE_DRAFT)
python "$bundle\public_selector_replay.py" --output .\replay_output
```

The wrapper emits `replay_report.json` and one `records/` directory per block. It only reads `source_records/` and the three public fixture arrays. It never opens evaluator truth and never invokes an endpoint scorer.

## Endpoint scoring and historical smoke

Each block was scored with the official handoff scorer using bootstrap 100 and then checked with the official verifier. All three verifier logs contain `PASS` and report valid pair, program, and action checks. Smoke commands and captured outputs are in `smoke/`.

The official scorer is permitted to read private evaluator arrays only after records are written. Those arrays are deliberately excluded from this draft. Therefore the selector policy is publicly replayable, while endpoint RMSE remains unavailable here and requires the private evaluator data supplied with the official handoff. `public_selector_replay.py` reports this explicitly as `requires_private_evaluator_data` and does not fabricate a score.

## Privacy and path result

`checks/path_private_scan.py` completed with `PATH_PRIVATE_SCAN_PASS`. No private directory, hidden truth file, or evaluator `.npz` appears in the draft. The only `.npz` files are the three public fixtures under `public_fixtures/`. Historical result files can retain provenance text from the original run, but the portable replay wrapper contains no hardcoded machine-specific path.

## 关于归档文件

目录中保留了部分历史审计和统计文件，用于论文追溯。它们不是组员复现的入口，也不需要逐个运行。课堂演示和复现验收统一以 `public_selector_replay.py` 的输出为准。
