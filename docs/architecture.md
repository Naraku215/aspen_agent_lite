# 系统架构

## 一句话

两个 skill，一个外壳：**设计侧出契约，执行侧按契约干活，系统只规定入口、路径和交付**。

```
用户需求
  │
  ▼
[设计侧] .qoder/skills/aspen-model-plan
  │  需求澄清 → 流程综合 → 物性/可达性 → 基准/规定/拓扑/压力 → tear → 冻结边界
  │  产出：cases/<id>/model_plan.md（lint PASS + 用户确认）
  ▼
[G1] 设计闸：lint 无 FAIL + 状态「已确认」
  │
  ▼
[执行侧] .qoder/skills/aspen-plus-simulation
  │  按 plan 执行；work/ 里建模型、跑收敛、审计、取数
  │  产出：model/（work.bkp/.inp/.rep/result.json/audit.json）+ results/
  ▼
[G2] 执行闸：run trusted + check_model 无 error + 与 plan §1 锚点对账
  │
  ▼
[G3] 交付闸：model/ + results/ + report.md 齐全；原件哈希未变
  │
  ▼
cases/<id>/report.md（templates/report.md）
```

## 为什么是两个 skill，而不是合并代码

- 设计侧不碰 Aspen，可以在任何机器上跑、可以离线 lint；执行侧依赖 Windows/Aspen/许可证。合并代码会把两边的依赖和失败面绑在一起。
- 两个 skill 都已在实际任务中验证；本仓库只做**资产快照 + 系统外壳**，避免重写已验证的内部编排。
- 未来任何一侧升级，按 `docs/sync.md` 同步即可；系统外壳不受影响。

## 资产归属

| 层 | 归属 | 本仓库怎么处理 |
|---|---|---|
| 设计工作流、9 节模板、lint、物性/可达性/块设计参考 | `aspen-model-plan` | 原样复制到 `.qoder/skills/` |
| 执行工作流、六条硬约束、plan 执行、脚本、参考、测试、评测 | `aspen-plus-simulation` | 原样复制；去掉 `.git`/缓存/lock 日志/`outputs/` |
| 入口、案例目录契约、临时文件规则、最终报告 | 本系统 | `AGENTS.md`、`cases/_template/`、`templates/report.md`、`docs/` |

**本仓库不做**：不重写两个 skill 的脚本，不新增第三层编排，不复制它们的知识到系统层（`examples/` 只做索引）。

## 设计原则

1. **Skill 是权威**：工作流、单位/压力/关键字契约、块知识、脚本行为均以两个 skill 为准。
2. **系统是薄壳**：只加"入口、路径、闸门、报告"四件事；任何额外抽象先问。
3. **路径即契约**：`inputs/` 只读、`work/` 临时、`model/`+`results/`+`report.md` 交付；写错位置就是 bug。
4. **单入口**：根 `AGENTS.md` 路由到两个 skill；不设"元 skill"，避免第三层编排。
5. **可移植**：`.qoder/skills/` 零配置（Qoder）；其他平台按 `docs/install.md` 安装；脚本不写死盘符。
6. **可同步**：保留来源、版本与本地补丁清单（`docs/sync.md`、`CHANGELOG.md`）。

## 本地补丁（相对上游的唯一改动）

1. 设计侧 `SKILL.md`：两处 `references/handoff.md` 断链改为指向执行侧 `../aspen-plus-simulation/SKILL.md` 的「按 plan 执行」。
2. 本系统的 `templates/report.md`：检查命令/证据路径改为执行侧 `check_model.py` 与 `model/audit.json`。
3. 系统层新增文件（README/AGENTS/docs/cases/examples/tools），不属于 skill。

除此之外，两个 skill 的文件内容未改。详见 `docs/sync.md`。