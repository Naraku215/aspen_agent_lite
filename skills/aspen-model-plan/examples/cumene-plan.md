# model_plan.md — 异丙苯（cumene）合成与闪蒸分离

| 项 | 值 |
|---|---|
| 版本 | v2 |
| 日期 | 2026-11-26 |
| 状态 | 已确认 |
| 执行侧 | aspen-plus-simulation |
| 目标 Aspen | V15.0 |
| 需求出处 | 案例 20261124-cumene（题设：苯 + 丙烯烷基化，丙烯单程转化率 90%，未反应丙烯循环） |

> 单位约定：全文「工程值 + 单位」，不做 SI 换算。压力统一用 bar（题设换算：0.25 MPa=2.5 bar，0.1 MPa=1 bar，0.7 kPa=0.007 bar）。

## 变更记录
| 版本 | 日期 | 变更 | 来源 |
|---|---|---|---|
| v1 | 2026-11-24 | 初稿 | 用户确认 |
| v2 | 2026-11-26 | 迁移为独立设计格式：补组成基准/总量基准列、反应关键字、冻结边界 | 格式升级 |

## §1 任务目标与验收判据

求 PRODUCT（分离器 SEP 底部液相）中异丙苯（PRO-BEN）的摩尔流量。

- 关键指标：异丙苯产量（kmol/hr）；PRODUCT 中异丙苯摩尔分数量级
- 验收判据：
  - 异丙苯产量 17–18 kmol/hr（来源：化学计量上限 18 kmol/hr × 丙烯总转化率 >90%，未反应丙烯随气相 RECYCLE 循环）
  - 丙烯单程转化 90%、未反应丙烯随 RECYCLE 回反应器
  - 若结果 ≈16.2 kmol/hr（无循环时的值），优先排查 RECYCLE 是否真正接回 REACTOR
- 量级锚：PRODUCT 异丙苯摩尔分数约 96–97%（少量丙烯与苯溶解损失，见 §3）

## §2 组分表

| 组分 | 数据库ID | 预期标签(≤8字符) | 角色 |
|---|---|---|---|
| 苯 | BENZENE | BENZENE | 主反应物 |
| 丙烯 | PROPENE | PROPENE | 主反应物（限制性） |
| 异丙苯 | CUMENE（按 CAS 98-82-8 检索，数据库 ID 以 SETUP 检索结果为准） | PRO-BEN | 产物 |
| （杂质/惰性） | — | — | 无（题设未给杂质，组成闭合 100%） |

## §3 物性方法与可达性

- 方法：RK-SOAVE（依据：苯/丙烯/异丙苯为非极性烃体系，决策树第 5 层）
- 关键二元对 BIP 核查清单：

| 二元对 | 关键性 | 预期来源 | 待核查项 |
|---|---|---|---|
| BENZENE–PROPENE | 关键（决定 RECYCLE/PRODUCT 气液分配） | 数据库 kij | 缺失静默取 0，执行侧逐对核查记 trace |
| BENZENE–PRO-BEN | 关键（决定苯的液相损失） | 数据库 kij | 同上 |
| PROPENE–PRO-BEN | 次要 | 数据库 kij | 同上 |

- 可达性上限：苯–丙烯–异丙苯无共沸，无精馏纯度上限问题。溶解效应：54 C、0.993 bar 下丙烯 K 值大（约 15–20）但仍有少量溶入液相，PRODUCT 预期含少量丙烯与苯（异丙苯摩尔分数约 96–97%），不影响题问的流量指标
- 单块物性覆盖：无

## §4 进料与流股基准

| 流股 | T (C) | P (bar) | 组成基准 | 总量基准 | 总流量 (kmol/hr) | 各组分 |
|---|---|---|---|---|---|---|
| FEED | 105 | 2.5 | MOLE-FLOW | MOLE-FLOW | 36 | BENZENE=18, PROPENE=18, PRO-BEN=0 |

> 流量基准：组分流量之和 36 = 总流量；零流量组分（PRO-BEN）显式 0。

## §5 模块表

| 模块 | 类型 | 物理规定（两项） | Aspen 关键字与参数（工程值+单位） | 备注 |
|---|---|---|---|---|
| REACTOR | RStoic | 压力 + 绝热（热负荷 0） | PRES=1 bar, DUTY=0；反应 1：COEF BENZENE=-1、PROPENE=-1，COEF1 PRO-BEN=+1；KEY_CID=PROPENE，CONV=0.9 | 化学计量与转化率均为规定输入（§9） |
| COOLER | Heater | 温度 + 压力 | SPEC_OPT=TP, TEMP=54 C, PRES=0.993 bar | 压降 0.7 kPa |
| SEP | Flash2 | 压力 + 绝热（热负荷 0） | SPEC_OPT=PD, PRES=0.993 bar, DUTY=0 | 与 COOLER 出口同温同压 |

> RStoic 的规定选项枚举以目标机 Aspen 为准；物理规定即 PRES=1 bar、DUTY=0、CONV=0.9。
> 若 RECYCLE 使 CONVERSION 语义失真（按总进料计），可改用 EXTENT 固定反应量（需变更请求，见 §8）。

## §6 拓扑与压力剖面

框线图：
```
FEED ──→ REACTOR ──→ COOLER ──→ SEP ──(V)──→ RECYCLE ──↩ 回 REACTOR（第二进料口）
                                   └─(L)──→ PRODUCT
```
连线清单：FEED→REACTOR, RECYCLE→REACTOR, REACTOR→COOLER, COOLER→SEP, SEP→RECYCLE, SEP→PRODUCT

逐节点压力剖面（绝对压力，防倒挂）：FEED 2.5 → REACTOR 1 → COOLER 0.993 → SEP 0.993 bar

> FEED 与 REACTOR 间 1.5 bar 压差由反应器吸收（题设）；REACTOR→COOLER 压降 0.007 bar；COOLER→SEP 零压降。

## §7 循环 tear 与收敛策略

- tear 流股：RECYCLE，初值 T=54 C、P=0.993 bar、总流量约 2 kmol/hr，
  组成（摩尔分数）PROPENE≈0.75 / BENZENE≈0.20 / PRO-BEN≈0.05（来源：气相为主的化学计量估计）
- 收敛策略：回路仅含 RStoic/Heater/Flash2，顺序模块 + Wegstein 应稳健
- 风险：RStoic CONVERSION 模式按反应器总进料（FEED+RECYCLE）计丙烯转化率；若迭代中 RECYCLE 估计 >2 kmol/hr，0.9×(18+r) 的苯消耗可能超苯投料出现限制性告警——tear 初值取小流量/零流量可避免；必要时改 EXTENT

## §8 设计冻结边界与执行约定

**冻结（改必须走变更请求）**：§2 组分集合、§3 物性方法与 BIP 结论、§5 规定选项与反应计量、§6 拓扑（含 RECYCLE 走向）、§1 验收判据。

**允许执行侧自主（记录即可）**：tear 初值、收敛方法与迭代参数、容差、求解顺序、绝对压与 ΔP 的等价表达、数值噪声级修正。

**需变更请求（执行侧只能提议）**：RStoic 由 CONVERSION 改 EXTENT、增删辅助单元（如塔前脱气闪蒸）、组分或物性变更。

变更请求格式：哪一条不合理 / 证据 / 建议改法 / 影响哪个指标。批准后本文件升版本、记变更记录并重跑 lint。

## §9 假设与限制清单

- 假设：丙烯单程转化率 0.9 按反应器总进料（FEED+RECYCLE）计；反应器压降 1.5 bar 由题设吸收；COOLER 压降 0.7 kPa；COOLER 与 SEP 零压降；液相溶解的丙烯与苯不设脱除路径
- 限制：未做 VLE 实验复核；无塔/无精馏段，不做纯度控制与水力学；CUMENE 数据库 ID 以目标机检索为准