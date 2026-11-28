# 变更记录

## v0.1.0 — 2026-11-27

首个系统化版本：把两个已验证 skill 合成一个标准化项目（设计侧 + 执行侧 + 系统外壳）。

### 新增
- 根 `AGENTS.md`：单入口、两条路线、三个闸门、路径契约、红线。
- 根 `README.md`：环境、5 分钟上手、产出位置、排错。
- `cases/_template/`：需求模板与案例说明。
- `templates/report.md`：最终交付报告（8 节）。
- `docs/architecture.md`、`docs/outputs.md`、`docs/install.md`、`docs/decision-record.md`、`docs/sync.md`、`docs/refactor-plan.md`。
- `tools/verify_system.py`：结构/断链/示例 lint/离线测试自检（无 Aspen）。
- `tools/new_case.py`：一键建案例（强制 ASCII、固定 inputs/work/model/results）。
- `tools/check_case.py`：案例结构与交付检查（`--confirmed` / `--delivery`，无 Aspen）。
- `model/audit.json`：交付证据（`check_model.py --json` 的输出）。

### 两个 skill 的基线
- `aspen-model-plan`：本地 13 个文件（2026-11-26）。
- `aspen-plus-simulation`：git HEAD `4c4adaa` + 工作树 `SKILL.md`「按 plan 执行」修改；复制 26 个文件。

### 本地补丁
- 设计侧 `SKILL.md`：两处 `references/handoff.md` 断链改为指向执行侧「按 plan 执行」。
- `templates/report.md`：检查证据改为 `model/audit.json` + `check_model.py`（不再引用 workbench 的 `checks/`）。

### 验证
- 设计侧示例 lint：`cumene` 35 项、`ng-flash` 34 项，均 0 fail 0 warn。
- 执行侧离线测试：9/9 OK。
- 系统自检：`python tools/verify_system.py` **45/45 全绿**（不含真实 Aspen）。
- 建案/检查工具实测：ASCII 校验、目录创建、带 plan 的结构检查 8/8。
- 副本与上游对照：执行侧逐字节一致；设计侧仅 SKILL.md 两处 handoff 引用不同。