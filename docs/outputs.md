# 产出位置与生命周期

## 案例目录

```
cases/<YYYYMMDD-ascii-slug>/
├── requirements.md      用户需求（只读；中文标题写在这里）
├── model_plan.md        设计侧产出（vN；状态 已确认；lint PASS）
├── inputs/              用户原始 .bkp/.inp/.rep/.pdf（只读，永不修改）
├── work/                全部临时文件（不进 git，不交付）
├── model/               最终模型与证据
├── results/             最终表格/图
└── report.md            最终报告（templates/report.md）
```

## 产物清单

| 路径 | 谁产生 | 性质 | 进 git |
|---|---|---|---|
| `requirements.md` | 用户/主 agent 整理 | 输入 | 是 |
| `model_plan.md` | `aspen-model-plan` | 设计契约 | 是 |
| `inputs/*` | 用户 | 原件，只读 | 是（如可公开） |
| `work/**` | 执行侧脚本/案例脚本 | 临时 | **否** |
| `model/work.bkp` | 执行侧 | 最终工作副本 | 是 |
| `model/work.inp` | 执行侧 `export('inp')` | 最终输入存档 | 是 |
| `model/work.rep` | 执行侧 `export('rep')` | 最终报告存档 | 是 |
| `model/result.json` | 执行侧 | 结果/假设/限制 | 是 |
| `model/audit.json` | `check_model.py --json` | 必填项审计证据 | 是 |
| `results/*.csv|*.xlsx` | 执行侧 | 取数结果 | 是 |
| `report.md` | 执行侧按模板写 | 交付报告 | 是 |

## 临时文件（只进 `work/`）

- 案例脚本（建模型、扫描、取数）、中间 `.bkp`、`_*.def`、`*.his`、`.dmp`、日志；
- `layout_bkp.py` 的输出（必须 `--out cases/<id>/work/...`）；
- 评测工作区（`evals/check.py <task> cases/<id>/work/eval`）；
- 锁目录（`ASPEN_LOCK_DIR=cases/<id>/work/lock`）；
- 失败运行的快照/诊断输出。

**交付报告不引用 `work/` 里的文件**；需要留证的内容（审计 JSON、结果 JSON）放 `model/` 或 `results/`。

## 不进仓库/不进案例的

- `%LOCALAPPDATA%\aspen-skill\capabilities.json`（能力缓存，按机器）；
- `.qoder/skills/` 内的任何运行时产物（脚本只读）；
- 用户目录、桌面、项目根散落的 `.bkp/.his/_*.def`。

## 命名与路径

- 案例目录：`YYYYMMDD-ascii-slug`，**纯 ASCII**；中文标题放 `requirements.md`。
- 工作目录避免空格与中文；Aspen 的临时文件/中文路径会出问题。
- 一次一个 Aspen 实例；锁用 `aspen_lock.py`（协作锁，不是安全边界）。

## 复现

```bat
:: 结构/断链/示例 lint/离线测试（不需要 Aspen）
python tools\verify_system.py

:: 案例结构 / 交付检查（不需要 Aspen）
python tools\check_case.py cases\<id> --confirmed --delivery

:: 设计检查
python .qoder\skills\aspen-model-plan\scripts\lint_plan.py cases\<id>\model_plan.md

:: 执行检查（需 Aspen）
python .qoder\skills\aspen-plus-simulation\scripts\check_model.py cases\<id>\model\work.bkp --json > cases\<id>\model\audit.json
python .qoder\skills\aspen-plus-simulation\tests\test_offline.py
python .qoder\skills\aspen-plus-simulation\tests\selftest_com.py
```