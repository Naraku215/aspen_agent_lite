# 示例

- 设计侧示例（`model_plan.md`）：
  - `skills/aspen-model-plan/examples/ng-flash-plan.md`（天然气加压闪蒸）
  - `skills/aspen-model-plan/examples/cumene-plan.md`（异丙苯，含循环）
- 执行侧评测输入（可直接当练习模型）：
  - `skills/aspen-plus-simulation/evals/inputs/ethanol_flash.bkp`（乙醇-水闪蒸）
  - `skills/aspen-plus-simulation/evals/inputs/ethanol_flash.rep`
  - `skills/aspen-plus-simulation/evals/inputs/rplug_missing_reac_temp.bkp`（必填项审计负例）

用法：用 `python tools/new_case.py <id> "<标题>"` 建案例，把示例 plan 或输入复制到 `inputs/`，按 `AGENTS.md` 的三闸门执行。