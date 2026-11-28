---
name: aspen-plus-simulation
description: 用已安装的 Aspen Plus 建立、运行、诊断化工流程模拟，做物料/能量衡算、换热与压缩负荷、反应/精馏/闪蒸计算；支持修改已有 .bkp、COM 批量扫参、.inp 导入、.rep 取数，以及 Cantera/CEA/手算复核。用户说“建个 Aspen 模型”“跑一下流程模拟”“核算换热/压降/转化率/能耗”“扫一下工况”“这段 simulation 跑不起来”时使用。不用于 HYSYS 油气/动态项目，也不用于不需要模型的纯工艺判断。
---

# Aspen Plus 流程模拟

## 定位与边界

工程师监督下的 AI 辅助建模与复核助手。当前能力边界：**已知模型改参/重算稳定（L1），给定完整设计基准可搭小模型并交付（L2 有条件）；不做自主流程综合（L3）、不做优化（L4）、不无人值守（L5）。**

- 不把“跑通”当“设计正确”；不把 `trusted=True` 当“GUI 必填项齐全”。
- 不用于 HYSYS 油气/动态；不需要跑模型的纯工艺判断，交给工艺专业。
- 需要流程综合/设计基准时，先用 `aspen-model-plan` 产出 `model_plan.md`，本 skill 按它执行（见「按 plan 执行」）。

## 先探测，再开工

Aspen 的 COM 入口随机器和版本变化，**不要凭记忆假设**。每台机器/每个 Python 环境第一次使用时跑一次：

```bash
python scripts/probe_aspen_com.py          # 写能力缓存，后续直接复用
```

探测区分三条通道，驱动按用途自动选：

| 通道 | 用途 | 典型 ProgID |
|---|---|---|
| `batch` | 批量建模、扫参、回归，无窗口 | 进程内 `Apwn.Document.IP*`（最快的可用项） |
| `gui` | 用户要“开着 GUI 看”、出流程图 | 进程外 `Apwn.Document.41.0` 等 |
| `inp` | `.inp` 导入并运行 | 进程外（进程内打不开 .inp） |

缓存位置 `%LOCALAPPDATA%\aspen-skill\capabilities.json`；Aspen 升级、Python 变了、或实际调用失败时重跑探测。**探测失败就停下来说明原因，不要猜一个 ProgID 硬跑。**

许可证只有一个席位：多个任务/子代理同时用 Aspen 时，前后调用 `scripts/aspen_lock.py acquire/release <任务名> <pid>`。探测本身也要用许可证，但脚本不自动排队；运行前确认没有别的 Aspen 任务。

## 任务路由

| 用户请求 | 先读 | 执行 |
|---|---|---|
| 用户给了 `model_plan.md`（设计侧产出） | 本文件「按 plan 执行」 | 照 plan 建，不重新设计 |
| 新工艺/没做过（无 plan） | `references/process-recipes.md` §1 | 锚点 → 最小核心单元 → 扩展 |
| 搭模型、选物性/反应器 | `references/model-building.md` | `scripts/aspen_com.py` |
| 改已有 .bkp、扫工况 | `references/com-automation.md` | `Aspen(bkp)` + `run()/scan` |
| 结果存疑、要独立复核 | `references/cross-validation.md` | `scripts/equilibrium_check.py`、手算 |
| 从 .rep/.sum 取数 | `references/report-extraction.md` | `scripts/parse_rep_template.py` |
| 交付前检查 | 本文件 §5 + `check_model.py` | `scripts/check_model.py` |
| 流程图太乱/要重排 | `references/com-automation.md` §8 | `scripts/layout_bkp.py` |
| COM 不通、要看 GUI | `references/gui-handoff.md` | 用户手动或 computer use |

## 按 plan 执行（有 model_plan 时）

设计侧给了 `model_plan.md` 时，本 skill 只执行、不重新设计：

- 读 plan 的 §1（目标与量级锚）、§2（组分）、§3（物性）、§4（进料基准）、§5（规定与参数）、§6（拓扑与压力）、§7（tear 初值）、§8（冻结边界）、§9（假设与限制）。
- 不重新选物性/选块/算锚点；物性、规定、参数、拓扑照 plan 做。**不读 `process-recipes.md`**（那是无 plan 时的配方）；`model-building.md` 只在需要执行细节时按节读（.inp 骨架、收敛、良性警告、五项自查）。
- §8 冻结：物理与答案（组分/物性/规定/拓扑/指标）不改；数值实现（tear 初值、收敛参数、容差、求解顺序）自主并记录；等价规定替换或增删辅助单元，先提**变更请求**（条目/问题/证据/建议/影响），批准后由设计侧改 plan，不自行改。
- §1 锚点是唯一对账基准。结果对不上锚点：先自查输入与单位，再停下回设计侧；**不改设计凑结果**。
- 交付的 `result.json` 里 assumptions / limitations 与 plan §9 对齐。

## 工作流

1. **定基准**：有 `model_plan.md` 时跳过（plan §2/§4 已定）；否则从需求书/PFD/用户参数里列出进料、目标 KPI、约束，分清“确定输入”和“工程假设”。假设写进交付文件的假设清单，不藏在脚本里。
2. **算锚点**：有 plan 时直接用 §1 的锚点，不重算；否则先知道结果该落在哪个量级。
   - 反应控制：Cantera/CEA 平衡或动力学（`equilibrium_check.py`），限定物种，标出惰性。
   - 相平衡/分离：手算 VLE、相对挥发度，或 DSTWU 简捷塔。
   - 换热/功：`Q=m·cp·ΔT`、`W=n·cp·ΔT/η`。
3. **搭最小核心单元**：只放决定这个工艺的那个单元（反应器、闪蒸、塔或换热器）+ 一个分离/换热，跑通、对锚点，再加循环和公用工程。一上来搭全流程，出了问题分不清是哪一块。
4. **运行并审计**：`run()` 看 `trusted`；`check_model.py` 查 GUI 必填项；再做 `model-building.md` §6 的五项自查。
5. **取数与交付**：节点或 .rep 取数，落 CSV/Excel；报告写清运行状态、警告处理、假设和未做的复核。交付前按 §5 检查。

## 不可违反的六条

1. **只改工作副本**：复制用户 .bkp 再改，原文件 SHA-256 前后一致。`run()` 返回 `model_sha256` 可追溯。
2. **取数前先 `run()`**：.bkp 带着保存时的旧结果，改输入不会清结果。
3. **`trusted` 只说明运行正常**：不说明必填项完整、相态合法、规定不冲突。交付前必须跑 `check_model.py`。
4. **单位逐个确认**：MET 下温度 K、压力 atm、热负荷 cal/sec，但压缩机轴功是 kW。读数前 `unit()`。
5. **组分用数据库名**：`METHANOL` / `CH4O`，不是 `CH3OH`；`run()['missing_properties']` 会抓这类问题。
6. **单席位排队 + ASCII 工作目录**：Aspen 对中文路径不友好；每个任务在自己的目录跑，避免 `_*.def/.his` 串味。

## 什么时候叫搭档

| 信号 | 叫谁 | 分工 |
|---|---|---|
| 淬冷“冻结”产物（等离子体、裂解、急冷） | Cantera 动力学 | 算单程转化率填 RStoic；Aspen 算 BOP |
| 温度 >3000 K 或电离 | NASA CEA | 同 T/P/进料三方比平衡；Aspen 的 Cp 可能已外推 |
| 低温催化用平衡块且允许 CH₄ | 先限定物种 / 改 REquil | 不限定就会全变甲烷（见配方 §2） |
| 毫秒级混合、冷热分区 | Fluent | 给停留时间分布，检验“充分混合” |
| 非标换热器、压降/振动是卖点 | HTRI | 负荷取 Aspen，传热/压降以 HTRI 为准 |
| 数字要进报价或保证值 | Python 手算 | 独立重算焓平衡和元素守恒 |

判据：两条独立路径偏差 1%～2% 且能说清来源，才算互证；差一个量级必有一方错，找第三条路。都不满足时，Aspen 单算 + 五项自查就够了。

## 交付物与结果格式

至少留下：工作副本 .bkp、关键工况 .rep、`result.json`、警告清单及处理结论、假设与限制清单。交付前用 `python scripts/check_model.py work.bkp --require work.bkp work.rep result.json` 检查模型和缺件。

`result.json` 建议字段（与 `run()` 返回值对齐）：

```json
{
  "source_model": "work/model.bkp",
  "model_sha256": "…",
  "run_status": 8,
  "trusted": true,
  "warnings": ["…"],
  "assumptions": ["…"],
  "limitations": ["未做 VLE 实验复核", "未做塔板水力学"],
  "artifacts": ["model.rep", "results.csv"]
}
```

## 常见错误

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 只试一个 ProgID 就判定 COM 不可用 | 白走 GUI/computer use 一大圈 | 跑 `probe_aspen_com.py`，它测全部注册项 |
| 交付前只看 `trusted` | 漏必填项（RPlug 的 `REAC_TEMP`） | `check_model.py` + GUI 状态栏 |
| 平衡块允许生成 CH₄ | 甲醇/合成气全变甲烷，模型照常收敛 | 限定物种或 REquil（配方 §2） |
| 改完输入直接读数 | 读到上一次的结果 | 先 `run()` |
| 凭记忆写关键字/组分名 | 设置被拒，或更糟：被接受但物性全缺 | `options()`、`tree`、`missing_properties` |
| 从 GUI 界面抄数 | 下次对不上账 | 从节点/.rep 取数落 CSV |
| 直接改用户 .bkp | 回不去 | 工作副本 + 哈希核对 |
| 已知良性警告每轮重查 | 新问题被淹没 | 对照 `model-building.md` §5，只看新增/变化 |

## 文件索引

- `references/process-recipes.md`：新工艺七步（无 plan 时）、甲烷化陷阱、各工艺配方、验证状态。有 `model_plan.md` 时不用读。
- `references/model-building.md`：.inp 模板、物性方法、反应器选型、收敛排错、良性警告、五项自查。
- `references/com-automation.md`：通道选择、标准流程、坑表、节点路径、扫描、**布局**。
- `references/cross-validation.md`：Aspen 与 Cantera/CEA/Fluent/HTRI/手算的分工与记录格式。
- `references/report-extraction.md`：.rep/.sum/.his 格式与取数。
- `references/gui-handoff.md`：COM 不可用或必须人工看 GUI 时的任务书模板。
- `scripts/probe_aspen_com.py`：能力探测 + 缓存。
- `scripts/aspen_com.py`：薄驱动（打开/新建、读写、运行、导出、警告、扫描、反应）。
- `scripts/check_model.py`：必填项审计（RPlug `REAC_TEMP`、RadFrac、RStoic 等）。
- `scripts/layout_bkp.py`：可见打开一次，生成规整流程图并另存。
- `scripts/parse_rep_template.py`：.rep → CSV。
- `scripts/equilibrium_check.py`：Cantera 平衡锚点（可选依赖）。
- `scripts/aspen_lock.py`：单席位排队锁（PID 所有权）。
- `tests/`：离线测试 + 需 Aspen 的回归；`evals/`：可复现评测。