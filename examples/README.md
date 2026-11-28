# 示例

本系统不重复存放 skill 自带的示例：

- 设计侧示例（`model_plan.md`）：
  - `.qoder/skills/aspen-model-plan/examples/ng-flash-plan.md`（天然气加压闪蒸）
  - `.qoder/skills/aspen-model-plan/examples/cumene-plan.md`（异丙苯，含循环）
- 执行侧评测输入（可直接当练习模型）：
  - `.qoder/skills/aspen-plus-simulation/evals/inputs/ethanol_flash.bkp`（乙醇-水闪蒸）
  - `.qoder/skills/aspen-plus-simulation/evals/inputs/ethanol_flash.rep`
  - `.qoder/skills/aspen-plus-simulation/evals/inputs/rplug_missing_reac_temp.bkp`（必填项审计负例）

P2 将增加一个完整案例（`examples/ethanol-flash/`）：requirements → model_plan → 执行 → `report.md`，作为系统的黄金路径样板。