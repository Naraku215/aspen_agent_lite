# Aspen 建模系统 · 工作规则

本项目由两个 skill 组成：**设计侧** `skills/aspen-model-plan`（产出 `model_plan.md`，不调用 Aspen）与**执行侧** `skills/aspen-plus-simulation`（按 plan 建模型、运行、取数、交付）。本文件规定**路由、路径和闸门**；各 skill 的内部工作流、脚本、参考以各自 `SKILL.md` 为准。

## 路线

| 用户情况 | 走法 |
|---|---|
| 完整任务（默认） | 设计侧起草 `cases/<id>/model_plan.md` → 用户确认 → 执行侧按 plan 执行 → `templates/report.md` 出 `cases/<id>/report.md` |
| 已有确认过的 `model_plan.md` | 直接走执行侧「按 plan 执行」一节 |
| 无 plan 的小任务（改参/取数/扫工况） | 执行侧的无 plan 路由（`process-recipes.md`），但仍按本文件的路径契约存放 |

平台若未自动加载 skill，直接读对应 `skills/<name>/SKILL.md`；技能目录的注册方式见 `docs/install.md`。

## 案例目录（固定契约）

```
cases/<YYYYMMDD-ascii-slug>/     # 目录名必须 ASCII
├── requirements.md              # 用户输入/需求（只读）
├── model_plan.md                # 设计侧产出（vN，状态 已确认，lint PASS）
├── inputs/                      # 用户原始 .bkp/.inp/.rep（只读，永不修改）
├── work/                        # 全部临时：脚本、中间 .bkp、.his、扫描、日志、锁
├── model/                       # 最终：work.bkp / work.inp / work.rep / result.json / audit.json
├── results/                     # CSV / XLSX / 图
└── report.md                    # 最终报告（templates/report.md）
```

- **写文件只准落在当前 `cases/<id>/` 内。** 不许写 `skills/`、`templates/`、`docs/`、`examples/`、用户输入目录。
- 临时文件一律进 `work/`；最终交付只放 `model/`、`results/`、`report.md`。
- 原始 `.bkp/.inp` 先复制到 `model/` 或 `work/` 再改；原件 SHA-256 前后一致（执行侧 `check_model.py --expect-sha256` 核对）。

## 三个闸门

### G1 设计闸（进入执行前）
- `model_plan.md` 由 `aspen-model-plan` 起草，`python skills/aspen-model-plan/scripts/lint_plan.py cases/<id>/model_plan.md` **无 FAIL**。
- 用户逐节确认后，把头部状态改为「已确认」；未确认不许开工。
- 指标物理不可达（共沸上限/溶解气/平衡限制）在 G1 就返回改需求，不带病执行。

### G2 执行闸（进入交付前）
- 执行侧 `run()` 后 `trusted` 为真（但 trusted ≠ 必填项齐全）。
- `python skills/aspen-plus-simulation/scripts/check_model.py cases/<id>/model/work.bkp --require cases/<id>/model/work.bkp cases/<id>/model/work.rep cases/<id>/model/result.json --json > cases/<id>/model/audit.json` 无 error（audit.json 是最终证据，放 `model/` 不放 `work/`）。
- 关键结果与 plan §1 的锚点对账；对不上先查输入/单位，**不许改设计凑结果**。
- 需要 GUI 目视时，记录看的是什么、视口/缩放与截图证据。

### G3 交付闸
- `model/`（工作副本 `.bkp`、`.inp`、`.rep`、`result.json`、`audit.json`）、`results/`、`report.md` 齐全。
- `result.json` 的 assumptions / limitations 与 plan §9 对齐。
- `report.md` 按 `templates/report.md` 的 8 节写；每个数字注明来源；"未验证"单列；不引用 `work/` 里的临时文件。
- 原始输入哈希未变；案例可被新会话按 plan 重放。
- `python tools/check_case.py cases/<id> --confirmed --delivery` 全绿。

## 命令（相对仓库根）

```bat
:: 新建案例 / 案例结构检查（都不需要 Aspen）
python tools\new_case.py 20261127-ng-flash "案例标题"
python tools\check_case.py cases\<id>
python tools\check_case.py cases\<id> --confirmed --delivery

:: 系统自检（不需要 Aspen）
python tools\verify_system.py

:: 首次/升级后
python skills\aspen-plus-simulation\scripts\probe_aspen_com.py

:: 设计 lint
python skills\aspen-model-plan\scripts\lint_plan.py cases\<id>\model_plan.md

:: 离线自检（不需要 Aspen）
python skills\aspen-plus-simulation\tests\test_offline.py

:: 必填项审计 + 缺件检查
python skills\aspen-plus-simulation\scripts\check_model.py cases\<id>\model\work.bkp --require cases\<id>\model\work.bkp cases\<id>\model\work.rep cases\<id>\model\result.json --json > cases\<id>\model\audit.json

:: 取数
python skills\aspen-plus-simulation\scripts\parse_rep_template.py cases\<id>\model\work.rep --csv cases\<id>\results\streams.csv
```

## 临时文件与锁

- 执行侧脚本产生的 `_*.def`、`*.his`、中间 `.bkp`、扫描 CSV、日志、`layout_bkp` 输出：全部放 `cases/<id>/work/`；`layout_bkp.py` 必须显式 `--out cases/<id>/work/...`。
- 锁：运行前设置 `ASPEN_LOCK_DIR=cases/<id>/work/lock`（跨案例共享时用 `%LOCALAPPDATA%\aspen-skill\lock`）；`aspen_lock.py acquire/release`。
- 能力缓存保持在 `%LOCALAPPDATA%\aspen-skill\capabilities.json`，不进仓库。
- 评测工作区：`python skills/aspen-plus-simulation/evals/check.py <task> cases/<id>/work/eval`。

## 红线

1. `skills/`、`templates/`、`docs/`、`examples/` 只读；案例内所有改动只发生在 `cases/<id>/`。
2. `model_plan.md` 不出现 COM 路径/建模脚本调用（设计侧 lint 会拦）。
3. 执行侧不重新选物性/选块/改拓扑；需要变更时按执行侧「变更请求」格式回到设计侧，批准后 plan 升版本 + 重跑 lint。
4. 不把 `trusted=True` 当"必填项齐全/设计正确"；不把 `work/` 里的中间结果当交付。
5. 一次只跑一个 Aspen 实例；工作目录 ASCII；不在 GUI 与批量任务之间抢同一席位。
6. 不修改 `inputs/`；不在用户目录、skill 目录、仓库根写临时文件。

## 阅读纪律

- `aspen-model-plan`：先读它的 `SKILL.md`，只在需要时读对应 `references/blocks-*.md`、物性、可达性。
- `aspen-plus-simulation`：有 plan 时读 `SKILL.md` 的「按 plan 执行」，**不读 `process-recipes.md`**；执行细节按需读 `model-building.md`、`com-automation.md`。
- 不预读全部参考；按当前步骤取用。