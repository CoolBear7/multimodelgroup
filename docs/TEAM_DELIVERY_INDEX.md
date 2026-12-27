# PhysExplore 交付索引

## 给组员的第一条指引

第一次拿到包时，先读 `START_HERE.md`。它给出课堂展示顺序、唯一需要运行的复现命令，以及成功后应该看到的数字。不要从目录里的审计脚本开始读。

## 组员版故事

我们研究的是一个窄而完整的多模态科学循环。模型先从公开观测中选择测量动作，动作冻结后再把测量结果写回可执行程序。我们的主方法不重新优化动作，而是用公开重复观测做 leave-one-out 内部验证，判断是否安全放宽程序修正的 clamp。默认路径保持不变，只有通过逐折安全检查的少数边界 episode 才切换。

课堂上按这条线讲就够了：**先拆开动作、程序和评分三个端点 → 用安全 gate 选择程序修订 → 在三组报告上验证 RMSE 和 validity → 展示同一 gate 已接入端到端动作链路**。主结果是程序修订相对 fixed multiplicative fusion 更准，切换很稀疏，validity 保持 `1/1/1`。
## 实验对象和报告块

实验对象不是抽象的模型分数，而是 PhysExplore 的 one-query 热学模拟器 episode。每个 episode 有 task、文本和图像观测以及初始 `plate.py`，模型从 12 个动作里选一次测量，再更新可执行程序。我们冻结已有的多模态源记录，只对动作冻结后的程序修订做实验。

- Sol 组（`v3_002`）是 Sol 的 48 条固定记录。
- Sol-high 组（`v3_003`）是 Sol-high 的 48 条固定记录。
- 兼容性检查（`b1`）是复用Sol 组 fixture rows 的 16 条检查，不是第三个独立复现。

实验比较 fixed multiplicative fusion、固定 clamp `cross025` 和 selective gate。主输出是 executable-program RMSE、validity 和 switch count。

## 交付物

- `../deliverables/论文.pdf` 是 9 页 NeurIPS 格式论文。
- `../deliverables/展示PPT.pptx` 是课堂上的 9 页、约 4 分钟展示稿。
- `SATURATION_GATE_README.md` 是方法摘要和结果边界。
- `../repro/` 是可以独立解压运行的公开 selector replay 包。
- `saturation_gate/` 保存方法规范、审计记录、论文源码、PPT 源文件和讲稿。

## 一句话讲清楚我们做了什么

我们实现了一条可审计的选择性程序校准链路。动作和源记录先冻结，默认使用固定 clamp，只有在候选修订通过逐折安全检查时才放宽修正范围，最终程序修订沿同一条端到端链路评分。

## 主结果

| 课堂名称 | 复现包内部 ID | selective RMSE | fixed clamp | fixed multiplicative | 选择性切换 |
|---|---|---:|---:|---:|---:|
| Sol 组 | `v3_002` | 0.020188 | 0.023792 | 0.039936 | 3/48 |
| Sol-high 组 | `v3_003` | 0.018859 | 0.021734 | 0.036622 | 2/48 |
| 兼容性检查 | `b1` | 0.026661 | 0.031137 | 0.045399 | 1/16 |

“Sol 组/B”和“兼容性检查”是 PPT 里的课堂名称。论文和复现包保留内部 ID，方便逐条核对记录。

## 可复现的范围

按 `START_HERE.md` 的命令从解压后的 bundle 路径调用 `public_selector_replay.py`，可以复现 selector 决策、记录数和切换次数。公开压缩包不包含 evaluator-side 的私有数组，因此报告中的 `endpoint_rmse.status = requires_private_evaluator_data` 是公开边界的预期状态。它不影响 selector replay 的成功退出。

## 论文主张的边界

论文主张是 saturation-aware selective calibration 在 Sol 组、Sol-high 组和一个兼容性检查上降低 executable-program RMSE，同时在三组报告上保持零回归 gate。动作本身是冻结的，因此当前证据不宣称动作价值优越性或跨模型家族迁移。

## 源码和复现入口

- 方法规则：`../src/SATURATION_AWARE_SELECTIVE_CALIBRATION_SPEC.md`
- gate 执行逻辑：`../repro/source/IMPROVEMENT_CASE_DIAGNOSIS_GATE.py`
- PPT 讲稿：`../presentation/notes.txt`
- 论文源码：`../paper/main.tex`
- 作者模板：`../paper/authors.tex`

论文源码保留 5 行作者贡献百分比模板，提交前由组员填写。







