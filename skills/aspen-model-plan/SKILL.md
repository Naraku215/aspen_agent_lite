---
name: aspen-model-plan
description: 起草 Aspen Plus 流程模拟的建模设计方案（model_plan.md）：需求澄清、流程综合、物性方法与 BIP 决策、共沸/溶解气可达性判定、进料显式基准、模块规定（工程值+单位）、拓扑与压力剖面、tear 初值、量级锚、设计冻结边界，并用离线 lint 确定性校验。用户说「设计个流程」「起草建模方案」「这个工艺怎么搭 Aspen」「指标物理上可不可达」「写 model_plan」时使用。只做设计，不搭模型、不调用 Aspen/COM，执行交给 aspen-plus-simulation 或人工 GUI。
---

# Aspen Plus 建模设计方案（model_plan）

## 定位与边界

- 设计侧：把用户需求变成可执行、可验收、无歧义的 `model_plan.md`；执行侧（`aspen-plus-simulation`、人工 GUI 或别的工具）拿它搭模型、跑模拟、审计取数。
- 本 skill 只做设计：**不调用 Aspen / COM，不搭模型，不跑模拟**。
- 不需要模型的纯工艺问答不属于本 skill。

## 开工

1. 明确要回答的问题：产量？纯度？回收率？负荷？量级？验收怎么判？
2. 定输出路径：默认 `<当前工作目录>/model_plan.md`；用户给了案例目录就写进案例目录。
3. 读 `assets/model_plan-template.md` 并复制起稿——不自行发明章节。拿不准细节时看 `examples/`（简单案例 `ng-flash-plan.md`、带循环案例 `cumene-plan.md`）。

## 工作流（对话推进，逐节确认）

0. 复制模板，填头部：版本 v1、日期、状态「草案」、执行侧、目标 Aspen、需求出处。
1. **需求澄清（§1）**：一句话目标 + 关键指标 + 验收判据。缺关键输入时带推荐默认值提问，一次 1–2 个；分清「确定输入」与「工程假设」。
2. **流程综合（§6 草案）**：选单元、定拓扑、循环与吹扫。只放能回答问题的单元，不堆块；单元多了先给最小核心链，再扩。
3. **物性与可达性（§3）**：读 `references/property-method.md` 定方法；读 `references/feasibility-anchors.md` 判共沸上限、溶解气损失、平衡/动力学限制。**指标不可达立即告知用户改指标**，不带着不可能的目标往下写。
4. **定基准（§2/§4/§5）**：组分数据库名与标签、进料显式组成基准/总量基准、模块规定 + 参数 + Aspen 关键字。按 §5 将出现的块族读 `references/blocks-*.md`（只读需要的族）。
5. **量级锚（§1）**：用 `references/feasibility-anchors.md` 的手算/估算，给出关键结果应落的量级与来源（公式/文献/试验/假设）。
6. **循环与收敛（§7）**：tear 流股、初值估法、收敛策略、累积与限制性反应物风险；无循环就写「本节不适用」。
7. **冻结与假设（§8/§9）**：分级冻结（见下）、变更请求格式、工程假设与限制。
8. **自检与确认**：跑 `python scripts/lint_plan.py <plan>`，FAIL 清零；逐节请用户确认；确认后状态改「已确认」、变更记录写「用户确认」。

## 硬约束

1. **单位**：工程值 + 单位（30 C、10 bar、100 kmol/hr、200 kW），不做 SI 换算、不写换算列；无量纲量标注「无量纲」。
2. **组分**：数据库名（`METHANOL` 不是 `CH3OH`），标签 ≤8 字符；ID 以目标机 Aspen 版本检索为准，不猜（可给 CAS 号作线索）。
3. **进料基准**：显式声明组成基准（MOLE-FRAC / MASS-FRAC / MOLE-FLOW / MASS-FLOW）与总量基准；分数基准必须配显式正总流量且闭合 ≤1e-6；流量基准组分之和 = 总流量；零流量组分显式 0；不写隐含默认。
4. **模块**：每个模块写清物理规定（两项）+ 参数值 + Aspen 关键字；只写参数不写规定 = 未完成。
5. **压力**：逐节点给绝对压力，防倒挂；升压只能由泵/压缩机实现。
6. **纯度指标**：用 Design Spec（目标纯度 + Vary RR 或 D:F），不得固定 D:F。
7. **设计即契约**：plan 里不出现 COM 路径、建模脚本调用（lint 会拦）。
8. **可达性**：超物理上限的指标必须写进 §3 并在 §1 标注，别让用户建完才知道到不了。

## 设计冻结边界（§8 固定写法）

判据一句话：改动是否改变用户那个答案的物理定义——改变就回设计侧，不改变就执行侧自主并记录。

- **冻结**：§2 组分集合、§3 物性方法与 BIP 结论、§5 规定选项与反应计量、§6 拓扑、§1 验收判据。
- **执行侧自主**：tear 初值、收敛方法与迭代参数、容差、求解顺序、绝对压↔ΔP 等价表达、数值噪声级修正。
- **需变更请求**：等价规定替换、增删辅助单元（脱气闪蒸/吹扫/中间罐）、组分或物性变更。
- 变更请求格式与回执对齐见执行侧 `../aspen-plus-simulation/SKILL.md` 的「按 plan 执行」一节。

## 选块速查（细节读对应 references，不确定再看）

| 任务 | 首选 | 备选 / 注意 |
|---|---|---|
| 混合 / 分流与吹扫 | Mixer / FSplit | 分流留一股为平衡流 |
| 加热冷却到 T,P / 规定负荷 | Heater | HeatX 两股换热用 DESIGN 模式 |
| 气体升压 / 液体升压 / 降压 | Compr / Pump / Valve | 效率按类型匹配（SEFF vs PEFF） |
| 气液闪蒸 / 三相 / 液液 | Flash2 / Flash3 / Decanter | 需 LLE 物性 |
| 精馏 / 初筛 / 萃取 | RadFrac / DSTWU·ConSep·Distl / Extract | 严格模型交付用 RadFrac |
| 已知转化率 / 已知平衡 / 平衡上限 / 产物分布 | RStoic / REquil / RGibbs / RYield | 循环内注意 CONV 语义，必要时 EXTENT |
| 动力学反应器 | RCSTR / RPlug | 需要可信动力学参数 |
| 固体处理与气固/液固分离 | Crusher·Classifier·Crystallizer·Dryer·Cyclone·ESP·FabFl·Filter·Cfuge·CfFilter·CCD | 固体子物流与 PSD |
| 电解制氢 | Electrolyzer | V15+；碱性配 ELECNRTL |

## 渐进披露（绝不预读）

| 需要 | 读 |
|---|---|
| 物性方法、BIP 完备性 | `references/property-method.md` |
| 共沸/溶解气/平衡限制、常识区间、锚点手算 | `references/feasibility-anchors.md` |
| 反应器 | `references/blocks-reactors.md` |
| 精馏 / 闪蒸 / 萃取 | `references/blocks-separation.md` |
| 换热 / 压力 / 混合分流 | `references/blocks-heat-pressure.md` |
| 固体 / 电化学 | `references/blocks-solids-electro.md` |
| 与执行侧交接、单位/压力/关键字契约 | 执行侧 `../aspen-plus-simulation/SKILL.md` 的「按 plan 执行」 |
| 官方案例定位（可选参照） | `references/example-library.md` |

## lint

```
python scripts/lint_plan.py path/to/model_plan.md
```

检查：头部与变更记录、九个章节完备、占位符残留、单位与无量纲标注、组成基准与闭合、模块规定与关键字、拓扑引用与压力倒挂、BIP 与可达性、循环与 tear、冻结边界、假设清单、执行细节泄漏（COM 路径 / 建模脚本调用）。退出码非 0 即有 FAIL；FAIL 必须清零，WARN 逐条判断并写进交付说明。

## 交付

- `model_plan.md`（状态「已确认」）+ lint 通过 + 用户逐节确认。
- 交接一句话：执行侧按 §2/§4/§5/§6 建，§8 冻结边界为准，§1 量级锚对账。
- 设计变更：执行侧提变更请求 → 本 skill 改 plan → 版本 +1 → 写变更记录 → 重跑 lint → 交回。