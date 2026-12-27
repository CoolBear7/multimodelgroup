# PhysExplore-5

这是上交 SAI 多模态课程大作业的可协作源码仓库。项目研究一个窄而完整的多模态科学代理循环：模型先根据公开观测选择测量动作，动作冻结后修订可执行程序，最后由 scorer 评估。

## 先看什么

1. 打开 [`docs/START_HERE.md`](docs/START_HERE.md)，先看完整故事和逐项结果。
2. 打开 [`docs/讲稿_代讲版.md`](docs/讲稿_代讲版.md)，组员可以直接代讲 9 页 PPT。
3. 查看 [`deliverables/展示PPT.pptx`](deliverables/展示PPT.pptx) 和 [`deliverables/论文.pdf`](deliverables/论文.pdf)。

## 我们做了什么

我们把动作、程序修订和执行评分拆成三个端点。主方法是 saturation-aware selective calibration。它默认使用固定 clamp，只有在修订命中边界、方向一致，并且三个公开 leave-one-out fold 都不变差、平均收益超过一个标准误、最差 fold 也改善时，才放宽程序修正。动作和源记录保持冻结。

主结果是 Sol 与 Sol-high 两组，以及一个 b1 兼容性检查的 executable-program RMSE 都低于 fixed multiplicative fusion，validity 保持 `1/1/1`，选择性切换为 `3/48、2/48、1/16`。b1 是兼容性检查，不是第三个独立复现。

实验对象具体是 PhysExplore 的 one-query 热学模拟器。每个 episode 有 task、文本和图像观测以及初始 `plate.py`，模型从 12 个动作里选一次测量。Sol 组（`v3_002`）来自 Sol 的 48 条固定记录，Sol-high 组（`v3_003`）来自 Sol-high 的 48 条固定记录，b1 是复用 Sol 组的 16 条兼容性检查。我们在这些已有记录上测试后测程序校准 gate，不重新训练模型，也不重选动作。

## 快速复现

在仓库根目录运行：

```powershell
python repro/public_selector_replay.py --output .\replay_output
```

如果缺少 NumPy：

```powershell
python -m pip install numpy
```

预期结果是三个 block 分别有 48、48、16 条记录，切换数为 3、2、1。公开 replay 复现 selector 决策和切换次数。官方 endpoint RMSE 需要 evaluator-side 私有数组，因此报告会显示 `requires_private_evaluator_data`。

## 目录

- `repro/` 公开 fixture、source records、selector replay、审计和 smoke 结果。
- `src/` 方法规范和审计脚本。
- `paper/` NeurIPS 论文源文件和作者模板。
- `presentation/` PPT 源文件、逐页 notes 和构建脚本。
- `deliverables/` 当前论文 PDF 和课堂 PPT。
- `docs/` 组员交接、故事线和代讲稿。

## 组员

- 熊祺（组长）
- 周俊祐
- 肖畅
- 谢宇凡
- 冯云飞

讲稿不预设讲解分工，组员自行决定一人连续讲或多人接力。

论文作者模板当前按每人 20% 编译，组内最终核算不同时直接修改 `paper/authors.tex`。

## 公开性边界

仓库只放公开 fixtures、selector records、方法源码、论文源文件和展示源文件。私有 evaluator truth 不在仓库中。


## 从源码重新生成

论文源码位于 `paper/`，在该目录运行 `tectonic -X compile main.tex` 可重新编译。PPT 的可编辑源文件位于 `presentation/`。构建脚本需要设置 `ARTIFACT_TOOL_RUNTIME` 指向本机的 artifact-tool runtime，当前提交包已经包含可直接展示的 `deliverables/展示PPT.pptx`，组员不需要重新构建才能代讲。

