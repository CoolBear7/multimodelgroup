# PhysExplore 组员交接说明

这份说明按第一次拿到压缩包的组员来写。课堂展示只需要看 PPT 和论文。想复现实验时，只需要运行一个 public replay 脚本，不需要先理解目录里的所有审计文件。

## 先用 60 秒理解我们做了什么

**研究问题**：在一个多模态科学代理循环里，模型先根据公开观测选择测量动作，再把测量结果写回可执行程序。我们想验证，能不能只用公开重复观测，在动作已经冻结后，安全地改进程序修订。

**我们的方法**：把动作选择、程序校准和执行评分拆成三个模块。程序校准默认使用固定 clamp，只有当候选修订在三个公开 leave-one-out fold 上都不变差、平均收益超过一个标准误、最差 fold 也改善时，才允许放宽边界。动作序列保持冻结，gate 只负责选择程序修订。

**我们得到的结果**：方法只在少数边界命中的 episode 上切换，但 Sol 组、Sol-high 组和兼容性检查都保持 validity `1/1/1`，并且相对 fixed multiplicative fusion 的程序 RMSE 更低。Sol 组、Sol-high 组和兼容性检查分别有 3、2、1 次切换。PPT 第 3–6 页讲方法和结果，第 8 页展示它如何接入端到端动作链路。

**这份作业的贡献**：我们交付了一个可审计的 selective calibration gate、一套官方 scorer/audit 记录、一个公开 selector replay，以及能在课堂上讲清楚的端到端演示。核心贡献是“在不打开 evaluator truth 的情况下，用公开重复观测做程序修订的安全筛选”。

| 你想回答的问题 | 直接看哪里 |
|---|---|
| 我们研究的循环是什么 | PPT 第 2 页、论文 Introduction |
| gate 到底怎么决定是否放宽 | PPT 第 3 页、方法规范 |
| 数字结果是什么 | PPT 第 4–6 页、`TEAM_DELIVERY_INDEX.md` |
| 如何现场复现 | 本文件“复现的最短路径” |
| 课堂上怎么讲 | `讲稿_代讲版.md`、`../presentation/notes.txt` |

## 实验对象和三组报告的关系

**“冻结”在这里的意思**：我们把 Sol 或 Sol-high 这次运行已经产生的动作、程序和 source record 当作固定输入，后续只测试程序校准 gate。它不是一个特殊数据集，也不是两个新的任务类型。

我们不是对一个抽象的“模型能力”做实验，而是在 **PhysExplore** 上做一次受控的后测程序校准实验。PhysExplore 是一个 one-query 热学模拟器。每个 episode 给模型公开的 `task.json`、`observations.txt`、`observations.png` 和初始 `plate.py`，模型从冻结的 12-action catalogue 里选一次测量动作，然后把测量结果写回可执行程序。我们拿到的是模型已经跑完的多模态 episode 记录，实验阶段不再训练或微调模型，也不重选动作。

| 课堂名称 | 复现包 ID | 实验对象 | 规模和作用 |
|---|---|---|---|
| Sol 组 | `v3_002` | Sol（`gpt-6.2-sol`）的一组固定记录，源运行标记为 `soft_evidence_gate` | 48 个 held-out episodes，主实验组 |
| Sol-high 组 | `v3_003` | Sol-high（`gpt-6.2-sol-high`）的一组固定记录，源运行标记为 controlled end-to-end hard gate | 48 个 held-out episodes，第二个异质实验组，query budget = 1 |
| 兼容性检查 | `b1` | 从 Sol 组复用的 fixture rows | 16 条兼容性检查，不是第三个独立复现 |

在这些固定记录上，我们逐 episode 比较三条程序路径：fixed multiplicative fusion、固定 clamp `cross025`，以及我们的 selective gate（只有安全条件通过时才使用 relaxed clamp `limit05`）。观测输入和源记录保持公开、固定，主输出是 executable-program RMSE、validity 和 selector switch count。

## 完整故事（从头讲到尾）

### 1. 我们从什么问题出发

多模态科学代理不是只生成一段文字。它要先看公开观测、决定下一步测什么，再根据新测量结果修订一个可以执行的科学程序。这里有两个容易混在一起的判断：动作选得好不好，以及程序改得准不准。我们把它们拆开，避免一个端点的变化掩盖另一个端点的变化。

### 2. 我们怎样把问题变成可测实验

PhysExplore 是一个 one-query 热学模拟器。每个 episode 包含 task、文本和图像观测以及初始 plate.py，模型从冻结的 12-action catalogue 选一次动作，再更新可执行程序。我们不重新训练模型，也不重选动作，而是冻结 Sol/Sol-high 已经产生的源记录，只在后测阶段测试程序修订 gate。这样每个实验都回答同一个问题：在不看 evaluator truth 的情况下，公开重复观测能不能告诉我们某个程序修订是否值得采用。

### 3. 我们观察到的关键现象

我们先在每条固定记录上对比 fixed multiplicative fusion 和固定 clamp `cross025`。大多数 episode 不需要改变，但少数程序修订会撞到负边界，出现明显的欠修正。直接把边界全部放宽会把安全性和收益混在一起，所以我们需要一个只在确有证据时才放宽的选择器。

### 4. 我们提出的方法

Saturation-aware selective calibration 默认保留固定 clamp。只有在候选修订命中负边界、放宽修订与默认修订同号，并且三个公开 leave-one-out fold 都不变差、平均收益超过一个标准误、最差 fold 也改善时，才切换到放宽 clamp。否则继续使用默认程序。这个 gate 只选择程序修订，不重新优化动作。

### 5. 我们怎样验证方法

我们把同一个 gate 运行在 Sol 组、Sol-high 组和一个 b1 兼容性检查上。三组报告的 validity 都是 `1/1/1`，动作序列保持不变。选择器只在 6 个 episode 切换，但每组报告的 selective RMSE 都低于 fixed multiplicative fusion。b1 复用 v3_002 的 fixture rows，用来检查实现兼容性，不把它冒充第三个独立复现。

### 6. 我们最终能宣称什么

主结论是：在动作冻结、只使用公开重复观测的条件下，这个 gate 能以稀疏切换的方式降低 executable-program RMSE，并保留完整的审计链路。课堂展示强调方法和端到端接入，论文则给出逐块数字、审计文件和复现边界。公开 replay 复现 selector 决策和切换次数，官方 endpoint RMSE 由 evaluator-side 数据完成。

### 7. 课堂上的收束方式

最后用一句话收束：**我们没有把科学代理做成一个更大的黑箱，而是把动作、程序和评分拆开，用公开观测为程序修订加上一道可审计的安全门，并把它接回完整的多模态实验链路。**
### 为什么这个方法可能有效

放宽候选只会在默认修正已经撞到负边界、放宽修正保持同一负号，而且三个公开 leave-one-out fold 都不变差时进入比较。平均收益还要超过一个标准误，最差 fold 也要改善。这个组合针对边界饱和造成的欠修正，同时限制切换范围并挡住明显回归。它是一个小范围的安全启发式，没有统计显著性或跨分布保证。

### 结果数字和边界

| 课堂名称 | selective RMSE | fixed multiplicative | fixed clamp | 切换 | validity |
|---|---:|---:|---:|---:|---|
| Sol 组（`v3_002`） | 0.020188 | 0.039936 | 0.023792 | 3/48 | 1/1/1 |
| Sol-high 组（`v3_003`） | 0.018859 | 0.036622 | 0.021734 | 2/48 | 1/1/1 |
| 兼容性检查（`b1`） | 0.026661 | 0.045399 | 0.031137 | 1/16 | 1/1/1 |

这三组报告的动作序列都保持不变。`b1` 复用了 Sol 组的 fixture rows，是兼容性检查，不是第三个独立复现。相对 fixed clamp 的比较很稀疏，不能讲成逐块显著优越性。公开 replay 能验证 selector 决策和切换次数，RMSE 需要 evaluator-side 数据。

### 作者信息

作者姓名已经写入论文模板：熊祺、周俊祐、肖畅、谢宇凡、冯云飞。贡献比例目前按每人 20% 编译，组内最终核算不同时直接修改 `../paper/authors.tex`。

所有成员都应记住主张边界。当前证据支持冻结动作下的可执行程序误差降低，不支持动作价值提高或广泛的模型家族优势。
## 先看什么

1. 打开 `../deliverables/展示PPT.pptx`，这是课堂上的 4 分钟版本。
2. 打开 `../deliverables/论文.pdf`，这是论文主文和参考文献。
3. 需要复现时，再打开 `../repro/`。

## 复现的最短路径

在 PowerShell 中执行下面的命令。请先切换到 GitHub 仓库根目录，不需要再次解压复现包。

```powershell
python .\repro\public_selector_replay.py --output .\replay_output
Get-Content .\replay_output\replay_report.json
```

如果 Python 报 `No module named numpy`，先安装唯一需要的运行依赖。

```powershell
python -m pip install numpy
```

## 你应该看到什么

脚本退出码应为 `0`，并在 `replay_output\replay_report.json` 中给出三组报告的结果。

| 课堂名称 | 复现包内部 ID | 记录数 | 选择性切换 |
|---|---|---:|---:|
| Sol 组 | `v3_002` | 48 | 3 |
| Sol-high 组 | `v3_003` | 48 | 2 |
| 兼容性检查 | `b1` | 16 | 1 |

报告中的 `endpoint_rmse.status = requires_private_evaluator_data` 是预期结果。公开包可以复现 selector 决策和切换次数，官方 endpoint RMSE 需要 evaluator-side 数据。这个状态不是脚本失败。

## 想看方法实现

按这个顺序看最省时间。

1. `../src/SATURATION_AWARE_SELECTIVE_CALIBRATION_SPEC.md` 看方法规则和结果表。
2. `../repro/source/IMPROVEMENT_CASE_DIAGNOSIS_GATE.py` 看 gate 的执行逻辑。
3. `../presentation/notes.txt` 看逐页讲稿。
4. `../repro/smoke/` 目录保存历史 smoke 输出和机器可读结果。

## 组员分工建议

- 讲 PPT 的组员直接照着 `讲稿_代讲版.md` 练习，再用 `notes.txt` 对照逐页时间。
- 写论文结果的组员优先看 `SATURATION_AWARE_SELECTIVE_CALIBRATION_SPEC.md` 和 `TEAM_DELIVERY_INDEX.md`。
- 做复现演示的组员只运行上面的三条命令，不要手动运行目录里的每个 Python 文件。
- 需要改作者信息时，编辑 `../paper/authors.tex`，保留 5 行贡献百分比模板。

## 文件关系

```text
multimodelgroup/
├── deliverables/       当前论文 PDF 和课堂 PPT
├── docs/               交接、完整故事和逐页代讲稿
├── paper/              NeurIPS 论文源文件
├── presentation/       PPT 源文件和 notes
├── repro/              公开 selector replay、fixtures 和审计
└── src/                方法规范和审计脚本
```

课堂展示时，先讲 `docs/讲稿_代讲版.md`，再打开 `deliverables/展示PPT.pptx`。现场复现时，从仓库根目录运行上面的 public replay 命令。

