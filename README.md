# Aspen 建模系统（aspen-agent-lite）

> v0.1 · 2026-11-27 · D1–D5 按默认执行（可改，见 `docs/decision-record.md`）；P3 真机验收与发布由你完成

把两个已验证的 skill 合成一个标准化项目：

- **设计侧** `aspen-model-plan`：把需求变成可执行、可验收、可 lint 的 `model_plan.md`；不碰 Aspen。
- **执行侧** `aspen-plus-simulation`：按 plan 建模型、跑模拟、审计取数、出交付物。
- **最终报告**：`templates/report.md`（本系统新增的统一交付报告）。

一个任务 = 设计 → 确认 → 执行 → 验收。内部编排、脚本、参考全部以两个 skill 为准，本仓库只提供入口、目录契约和交付格式。

## 环境要求

- Windows + 已安装的 Aspen Plus（版本由执行侧 skill 的探测决定）。
- Python 3.10+，能 `import win32com.client`（`pywin32`）。
- 可选的 Cantera 3.x（仅执行侧 `equilibrium_check.py` 用到）。
- 仿真工作目录必须是**纯 ASCII 路径**（Aspen 对中文路径不友好）。

```bat
python -c "import sys; print(sys.executable); import win32com.client; print('COM OK')"
python -m pip install -r .qoder\skills\aspen-plus-simulation\requirements.txt
```

## 5 分钟上手

1. 用 Qoder 打开本仓库根目录——`.qoder/skills/` 下的两个 skill 会被自动发现。
2. 首次使用执行侧，探测本机 Aspen 通道：

```bat
python .qoder\skills\aspen-plus-simulation\scripts\probe_aspen_com.py
```

3. 新建一个案例（目录名 ASCII，例如 `20261127-ng-flash`）：

```bat
python tools\new_case.py 20261127-ng-flash "天然气加压闪蒸"
```

旧办法 `xcopy /E /I cases\_template cases\20261127-ng-flash` 也可用。

4. 对 agent 说：

> 按 aspen-model-plan 为 cases/20261127-ng-flash 起草 model_plan；
> 确认后按 aspen-plus-simulation 执行，最后用 templates/report.md 出报告。

5. 依次通过三个闸门（详见 `AGENTS.md`）：plan lint PASS + 你确认 → 运行 + `check_model.py` + 锚点对账 → 报告齐全。

## 产出位置（固定契约）

```
cases/<YYYYMMDD-ascii-slug>/
├── requirements.md   # 你的需求（只读）
├── model_plan.md     # 设计侧产出（确认后执行侧才开工）
├── inputs/           # 你给的原始 .bkp/.inp/.rep（只读，永不修改）
├── work/             # 所有临时脚本、中间模型、.his、日志、锁（不进 git，不交付）
├── model/            # 最终模型：work.bkp / work.inp / work.rep / result.json / audit.json
├── results/          # CSV / XLSX / 图
└── report.md         # 最终报告（templates/report.md）
```

**交付只看 `model/` + `results/` + `report.md`。** 临时文件永远在 `work/`。

## 仓库结构

| 路径 | 作用 |
|---|---|
| `AGENTS.md` | 唯一入口：路线、闸门、路径契约、红线 |
| `.qoder/skills/aspen-model-plan/` | 设计侧 skill（原样复制） |
| `.qoder/skills/aspen-plus-simulation/` | 执行侧 skill（原样复制） |
| `templates/report.md` | 最终交付报告模板 |
| `cases/_template/` | 新案例模板 |
| `examples/` | 示例索引（P2 增加完整案例） |
| `docs/` | 架构、产出、安装、决策记录、同步、重构计划 |
| `tools/new_case.py` | 一键建案例（强制 ASCII + 固定目录） |
| `tools/check_case.py` | 案例结构/交付检查（无 Aspen） |
| `tools/verify_system.py` | 结构/断链/示例 lint/离线测试自检（无 Aspen） |

## 排错

- **COM 导入被拦**：`win32com` 报"应用程序控制策略已阻止此文件"时，换一个 Python 环境；不要擅自关闭 Windows 安全策略。
- **探测失败**：不要猜 ProgID；按执行侧 skill 的 `gui-handoff.md` 处理或问用户。
- **中文路径**：Aspen 会写出奇怪的临时文件；案例目录只用 ASCII。
- **单席位**：一次只跑一个 Aspen 任务；锁目录用 `ASPEN_LOCK_DIR`（见 `AGENTS.md`）。

## 状态与许可

- 两个 skill 为原样复制；本仓库只做系统化包装。许可证待定（见 `docs/refactor-plan.md` D6）。
- 上游来源与同步记录见 `docs/decision-record.md` 与 `CHANGELOG.md`。