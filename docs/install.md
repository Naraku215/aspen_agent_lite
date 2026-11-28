# 安装与首次运行

## 环境

- Windows + 已安装 Aspen Plus（版本不限，能力由执行侧探测决定）。
- Python 3.10+，能 `import win32com.client`；核心只依赖 `pywin32`。
- 可选：Cantera 3.x（仅 `equilibrium_check.py`）。
- 工作目录用纯 ASCII 路径。

```bat
python -c "import sys; print(sys.executable); import win32com.client; print('COM OK')"
python -m pip install -r .qoder\skills\aspen-plus-simulation\requirements.txt
```

## Qoder（零配置）

1. 用 Qoder 打开本仓库根目录。
2. `.qoder/skills/` 下的两个 skill 会被自动发现；在对话里确认能看到 `aspen-model-plan` 与 `aspen-plus-simulation`。
3. 首次使用执行侧：

```bat
python .qoder\skills\aspen-plus-simulation\scripts\probe_aspen_com.py
```

4. 跑系统自检（不需要 Aspen）：

```bat
python tools\verify_system.py
```

## Claude Code（按用户/项目安装）

Claude Code 读取 `.claude/skills/<name>/SKILL.md`。任选一种：

```powershell
# 项目级（在仓库根执行；仅本仓库有效）
New-Item -ItemType Junction -Path ".claude\skills\aspen-model-plan" -Target "$PWD\.qoder\skills\aspen-model-plan"
New-Item -ItemType Junction -Path ".claude\skills\aspen-plus-simulation" -Target "$PWD\.qoder\skills\aspen-plus-simulation"

# 或用户级（所有项目可用）
New-Item -ItemType Junction -Path "$HOME\.claude\skills\aspen-model-plan" -Target "D:\path\to\aspen-agent-lite\.qoder\skills\aspen-model-plan"
New-Item -ItemType Junction -Path "$HOME\.claude\skills\aspen-plus-simulation" -Target "D:\path\to\aspen-agent-lite\.qoder\skills\aspen-plus-simulation"
```

用 PowerShell 建 junction；Git Bash 的 `mklink /J` 在这种路径上不可靠。

## 其他 agent

- 入口：把根 `AGENTS.md` 作为工作区规则加载（或 `CLAUDE.md`/系统提示引用它）。
- skill：把 `.qoder/skills/<name>/SKILL.md` 及其目录注册为 skill/知识目录；`SKILL.md` 的 frontmatter 与目录名一致。
- 脚本按相对路径运行，不依赖 Python 包安装。

## 首次运行检查

1. `probe_aspen_com.py` 通过（batch/gui/inp 三通道至少 batch 可用）。
2. `python tools\verify_system.py` 全绿（结构、断链、示例 lint、离线测试）。
3. 用 `examples/README.md` 里的示例或 `cases/_template/` 建第一个案例。
4. 先设计（`aspen-model-plan`）→ lint → 确认；再执行（`aspen-plus-simulation`）。

## Windows 注意

- `win32com` 报"应用程序控制策略已阻止此文件"：换一个 Python 环境；不要擅自关闭 Smart App Control。
- Aspen 单许可证：一次一个任务；`ASPEN_LOCK_DIR` 指向案例 `work/lock`。
- 中文/空格路径会导致 Aspen 临时文件异常；案例目录只用 ASCII。
- 能力缓存写 `%LOCALAPPDATA%\aspen-skill\capabilities.json`，换机器/换 Python 后重跑探测。

## 许可

两个 skill 的许可证以各自上游为准（执行侧当前为"保留所有权利"，见其 `README.md`）。本系统仓库在发布前由仓库所有者确定许可证；在此之前按"保留所有权利"处理。