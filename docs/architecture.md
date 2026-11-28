# 系统架构

## 一句话

两个 skill，一条流水线：**设计侧出契约，执行侧按契约干活；项目层规定入口、路径与交付**。

```
用户需求
  │
  ▼
[设计侧] skills/aspen-model-plan
  │  需求澄清 → 流程综合 → 物性/可达性 → 基准/规定/拓扑/压力 → tear → 冻结边界
  │  产出：cases/<id>/model_plan.md（lint PASS + 用户确认）
  ▼
[G1] 设计闸：lint 无 FAIL + 状态「已确认」
  │
  ▼
[执行侧] skills/aspen-plus-simulation
  │  按 plan 执行；work/ 里建模型、跑收敛、审计、取数
  │  产出：model/（work.bkp/.inp/.rep/result.json/audit.json）+ results/
  ▼
[G2] 执行闸：run trusted + check_model 无 error + 与 plan 锚点对账
  │
  ▼
[G3] 交付闸：model/ + results/ + report.md 齐全；原件哈希未变
  │
  ▼
cases/<id>/report.md（templates/report.md）
```

## 为什么分成两个 skill

- 设计侧不碰 Aspen，可以在任何机器上离线运行与 lint；执行侧依赖 Windows/Aspen/许可证。分开后，设计可以独立评审，执行可以独立重跑。
- 两个 skill 各自职责清晰：设计侧决定"建什么、为什么"，执行侧决定"怎么建、怎么验"。接缝是 `model_plan.md`（9 节）+ 变更请求。

## 资产归属

| 层 | 内容 |
|---|---|
| 设计侧 | 9 节模板、需求/物性/可达性/块设计参考、离线 lint |
| 执行侧 | 工作流与硬约束、COM 驱动、必填项审计、布局、取数、测试、评测 |
| 项目层 | `AGENTS.md`（入口/闸门/路径）、`cases/` 契约、`templates/report.md`、`tools/` |

项目层不复制两个 skill 的知识；`examples/` 只做索引。

## 设计原则

1. **Skill 是权威**：工作流、单位/压力/关键字契约、块知识、脚本行为均以 `SKILL.md` 与其 references 为准。
2. **项目层只做四件事**：入口、路径、闸门、报告；不引入第三层编排。
3. **路径即契约**：`inputs/` 只读、`work/` 临时、`model/`+`results/`+`report.md` 交付；写错位置就是 bug。
4. **单入口**：`AGENTS.md` 路由到两个 skill；不设"元 skill"。
5. **平台无关**：skill 用标准 `SKILL.md` 目录；安装方式见 `docs/install.md`，脚本不写死盘符。
6. **可审计**：每个数字可追溯到 `model/` 或 `results/`；审计证据放 `model/audit.json`。