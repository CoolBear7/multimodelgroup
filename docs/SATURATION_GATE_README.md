# PhysExplore 方法摘要

第一次拿到包的组员请先读同目录的 `START_HERE.md`。下面这份文件用于快速理解方法和论文结果。

## 我们实现了什么

Saturation-aware selective calibration 默认保留固定的 cross-observation clamp `[-0.25,0.25]`。只有当 base-correction family 被选中、默认修正触及负边界、放宽修正与默认修正同号，并且每个公开 leave-one-out fold 都不变差、平均收益超过一个标准误、最差 fold 也改善时，才允许使用 `[-0.50,0.50]` 的修正。动作复制不变，最终修订进入同一条端到端门控链路。

## 主结果

| 课堂名称 | 复现包内部 ID | selective RMSE | fixed clamp | fixed multiplicative | 选择性切换 | validity |
|---|---|---:|---:|---:|---:|---|
| Sol 组 | `v3_002` | 0.020188 | 0.023792 | 0.039936 | 3/48 | 1/1/1 |
| Sol-high 组 | `v3_003` | 0.018859 | 0.021734 | 0.036622 | 2/48 | 1/1/1 |
| 兼容性检查 | `b1` | 0.026661 | 0.031137 | 0.045399 | 1/16 | 1/1/1 |

相对 fixed multiplicative fusion，三组 paired interval 都严格为负。fixed-clamp 对比是稀疏样本并含有 exact ties，因此论文把它表述为有界的 zero-regression 结果，不写成逐块显著性结论。兼容性检查复用了 Sol 组的 fixture rows，用于检查兼容性。

## 复现入口

进入 `START_HERE.md` 的“复现的最短路径”，解压 `../repro/` 后只运行 `public_selector_replay.py`。公开包包含 fixtures、records、scorer/verifier copies、smoke 日志和 SHA256 清单，不含 evaluator-side 私有数组。

## 论文和展示源文件

- `../paper/main.tex` 是论文源文件。
- `../paper/authors.tex` 保留 5 行作者和贡献比例模板。
- `../presentation/notes.txt` 是逐页讲稿。
- `../presentation/slides.in` 和 `../presentation/build_ppt_master.mjs` 是 PPT 源文件。





