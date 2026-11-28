# Aspen 建模系统

用 agent 完成 Aspen Plus 流程模拟：**先设计建模方案，再按方案建模型、跑收敛、出交付报告**。适合已有 Aspen 建模经验的工艺/设备工程师——重复、易错的操作交给 agent，设计判断和验收留给人。

## 项目组成

- **设计侧** `skills/aspen-model-plan`：需求澄清、流程综合、物性/可达性、进料基准、模块规定、拓扑/压力、冻结边界；产出 `model_plan.md`，用离线 lint 校验。不调用 Aspen。
- **执行侧** `skills/aspen-plus-simulation`：按 `model_plan.md` 建模型、运行、诊断、取数、交付检查；含 COM 驱动、必填项审计、流程图布局、`.rep` 取数、测试与评测。
- **项目层**：`AGENTS.md`（入口规则）、`cases/`（案例契约）、`templates/report.md`（交付报告）、`tools/`（建案/交付检查/系统自检）。

两个 skill 都是标准 `SKILL.md` 目录；任何能读取 `AGENTS.md` / `SKILL.md` 的 agent 平台都可以接入（Qoder、Claude Code、Codex、WorkBuddy 或自建 agent），安装方式见 [docs/install.md](docs/install.md)。

## 环境

- Windows + 已安装 Aspen Plus（版本不限，能力由执行侧探测决定）。
- Python 3.10+，能 `import win32com.client`（`pywin32`）。
- 可选：Cantera 3.x（仅平衡锚点脚本用到）。
- 仿真工作目录必须是纯 ASCII 路径（Aspen 对中文/空格路径不友好）。

```bat
python -c "import sys; print(sys.executable); import win32com.client; print('COM OK')"
python -m pip install -r skills\aspen-plus-simulation\requirements.txt
```

## 安装

把 `skills/` 下的两个目录注册到你的 agent 平台的技能目录，并把根目录 `AGENTS.md` 作为工作区规则。各平台的具体命令见 [docs/install.md](docs/install.md)。

## 快速开始

1. 首次使用执行侧，探测本机 Aspen 通道：

```bat
python skills\aspen-plus-simulation\scripts\probe_aspen_com.py
```

2. 新建案例（目录名 ASCII）：

```bat
python tools\new_case.py 20261127-ng-flash "天然气加压闪蒸"
```

3. 对 agent 说：

> 按 aspen-model-plan 为 cases/20261127-ng-flash 起草 model_plan；确认后按 aspen-plus-simulation 执行，最后用 templates/report.md 出报告。

4. 通过三个闸门（详见 `AGENTS.md`）：

- **G1 设计**：`model_plan.md` lint 无 FAIL + 你确认；
- **G2 执行**：`run` 完成 + `check_model.py` 无 error + 结果与 plan 的锚点对账；
- **G3 交付**：`model/` + `results/` + `report.md` 齐全，`tools/check_case.py --confirmed --delivery` 全绿。

## 产出位置（固定契约）

```
cases/<YYYYMMDD-ascii-slug>/
├── requirements.md   # 需求（只读）
├── model_plan.md     # 设计侧产出（确认后执行侧才开工）
├── inputs/           # 用户原始 .bkp/.inp/.rep（只读，永不修改）
├── work/             # 临时脚本、中间模型、.his、日志、锁（不进 git，不交付）
├── model/            # work.bkp / work.inp / work.rep / result.json / audit.json
├── results/          # CSV / XLSX / 图
└── report.md         # 交付报告（templates/report.md）
```

**交付只看 `model/` + `results/` + `report.md`；临时文件永远在 `work/`。**

## 目录

| 路径 | 作用 |
|---|---|
| `AGENTS.md` | 唯一入口：路线、闸门、路径契约、红线 |
| `skills/aspen-model-plan/` | 设计侧 skill |
| `skills/aspen-plus-simulation/` | 执行侧 skill |
| `templates/report.md` | 交付报告模板 |
| `cases/_template/` | 新案例模板 |
| `examples/` | 示例索引 |
| `docs/` | 架构、产出、安装 |
| `tools/new_case.py` | 一键建案例（强制 ASCII + 固定目录） |
| `tools/check_case.py` | 案例结构/交付检查（无 Aspen） |
| `tools/verify_system.py` | 结构/断链/示例 lint/离线测试自检（无 Aspen） |

## 排错

- **COM 导入被拦**：`win32com` 报"应用程序控制策略已阻止此文件"时，换一个 Python 环境；不要擅自关闭 Windows 安全策略。
- **探测失败**：不要猜 ProgID；停下告诉用户，按执行侧 skill 的流程处理。
- **中文路径**：Aspen 会写出异常临时文件；案例目录只用 ASCII。
- **单席位**：一次只跑一个 Aspen 任务；锁目录用 `ASPEN_LOCK_DIR`（见 `AGENTS.md`）。

## 许可

本仓库未声明开源许可证；使用、分发前请确认所在组织的要求与两个 skill 目录内的许可声明。