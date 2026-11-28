# Aspen 官方案例库（可选参照）

位置（本机）：`D:\Program Files\AspenTech\Aspen Plus V15.0\GUI\Examples\`，24 个分类、215 个 `.bkp`。

**定位**：设计阶段的**可选参照**，不是默认路径。用于：
- 不熟悉的物性体系（电解质、聚合物、固体、PVT 调优）
- 不熟悉的单元组合（速率法吸收塔、多级冷剂、结晶+干燥串联）
- 需要可信基准判断设计是否离谱

## 高价值定位表

| 要设计什么 | 先看哪个案例 |
|---|---|
| 最简闪蒸/入门 | `Getting Started\flash.bkp` |
| 电解质体系 | `Getting Started\elec1.bkp`、`elec2.bkp` |
| 原油常减压 | `Getting Started\crude.bkp`；`Energy\cdu.bkp` |
| 胺法脱碳（速率法） | `Carbon Capture\ELECNRTL_Rate_Based_MEA_Model.bkp` |
| 混合胺 / 碱液吸收 | `Carbon Capture\..._MEA+MDEA_Model.bkp`、`..._NaOH_Model.bkp`、`..._K2CO3_Model.bkp` |
| 反应+分离+循环全流程范式 | `Bulk Chemicals\cumene.bkp`；`Energy Analysis\2.1 Cumene Plant Base Case Model.bkp` |
| 甲醇合成（多路线） | `Bulk Chemicals\methanol synthesis - ici syntex quench reactor process.bkp`、`...lurgi two stage process.bkp` |
| 乙二醇全厂 | `Bulk Chemicals\Ethylene Glycol Plant Example.bkp` |
| 蒸发浓缩 | `Bulk Chemicals\Triple-Effect Evaporator.bkp` |
| 三相/液液分相 | `Batch Modeling\3phase.bkp`、`Bulk Chemicals\3phase.bkp` |
| 共沸/共沸精馏 | `Batch Modeling\Azeotrope.bkp` |
| 反应精馏 | `Batch Modeling\ReactiveDistillation.bkp` |
| 天然气脱水（TEG） | `Midstream\teg.bkp` |
| NGL 回收 | `Midstream\ngl.bkp` |
| 深冷 / 混合冷剂 | `Hydrogen\H2 cryogenic process.bkp`、`Single mixed refrigerant (SMR) PRICO precooling.bkp` |
| 电解槽 | `Hydrogen\Industrial Scale Alkaline Electrolyzer.bkp` |
| 气化 / IGCC | `Power\igcc.bkp` |
| RYIELD（热解/气化） | `Biofuel and Biochemicals\HTL RYIELD.bkp` |
| 固体干燥 | `Solids Modeling\1 Belt Dryer Base Case.bkp` |
| 结晶+干燥 | `Fertilizers\CrystallizationAndDrying.bkp` |
| 流化床 | `Solids Modeling\Fluidized bed reactor demo.bkp`、`CFB_Example.bkp` |
| 聚合物 | `Polymers\polypro.bkp`（PP）、`ps.bkp`、`pmma.bkp` |
| 分层建模（Hierarchy） | `How To\Hierarchy.bkp` |
| 数据回归 | `How To\datafit1.bkp` |
| 安全泄放 | `Safety\PRRELIEF.bkp` |

## 使用规则

- 案例只用于**读配方/对基准**，不直接作为交付模型。
- 引用案例时在 §9 写「参照案例 X，借鉴其 Y」；不要整段照抄参数而不说明来源。
- 案例文件名与分类可由执行侧直接打开核对；plans 里只写案例名，不写绝对路径（路径随机器变）。
- 若案例库行为与预期不符（打不开、版本差异），设计以本文档与官方文档为准，并在 §9 记限制。