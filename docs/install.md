# 安装

## 通用原则

- 把 `skills/` 下的两个目录注册到你所用 agent 平台的**技能目录**（支持 `SKILL.md` 即可）。
- 把仓库根的 `AGENTS.md` 作为工作区规则/入口加载；平台不自动读时，在任务里明确引用它。
- 脚本按相对路径运行，不需要安装成 Python 包。

## 环境

- Windows + 已安装 Aspen Plus（版本不限，能力由执行侧探测决定）。
- Python 3.10+，能 `import win32com.client`；核心只依赖 `pywin32`。
- 可选：Cantera 3.x（仅平衡锚点脚本）。
- 工作目录用纯 ASCII 路径。

```bat
python -c "import sys; print(sys.executable); import win32com.client; print('COM OK')"
python -m pip install -r skills\aspen-plus-simulation\requirements.txt
```

## Qoder

项目级（只在当前仓库生效）：

```powershell
New-Item -ItemType Directory -Force .qoder\skills | Out-Null
New-Item -ItemType Junction -Path ".qoder\skills\aspen-model-plan" -Target "$PWD\skills\aspen-model-plan"
New-Item -ItemType Junction -Path ".qoder\skills\aspen-plus-simulation" -Target "$PWD\skills\aspen-plus-simulation"
```

用户级（所有项目可用）：把上面目标改到 `$HOME\.qoder\skills\...`。

## Claude Code

```powershell
New-Item -ItemType Directory -Force .claude\skills | Out-Null
New-Item -ItemType Junction -Path ".claude\skills\aspen-model-plan" -Target "$PWD\skills\aspen-model-plan"
New-Item -ItemType Junction -Path ".claude\skills\aspen-plus-simulation" -Target "$PWD\skills\aspen-plus-simulation"
```

也可复制到 `$HOME\.claude\skills`。用 PowerShell 建 junction；Git Bash 的 `mklink /J` 在这种路径上不可靠。

## Codex

- 在仓库根打开即可加载 `AGENTS.md`。
- 若你的 Codex 版本支持自定义 skills 目录，把 `skills/aspen-model-plan` 与 `skills/aspen-plus-simulation` 加入该目录；不支持时，在任务中直接引用 `skills/<name>/SKILL.md` 作为知识文件。

## WorkBuddy / 其他平台

- 用平台的技能/知识库导入功能，选择 `skills/<name>/SKILL.md`；或把 `skills/` 目录加入工作区知识源。
- 入口规则引用根目录 `AGENTS.md`；平台若无工作区规则机制，把 `AGENTS.md` 内容作为系统提示/项目说明。

## 首次运行

```bat
python tools\verify_system.py
python skills\aspen-plus-simulation\scripts\probe_aspen_com.py
```

`verify_system.py` 不需要 Aspen，检查结构、引用、示例 lint 与离线测试；`probe` 探测本机 Aspen 通道，缓存写到 `%LOCALAPPDATA%\aspen-skill\capabilities.json`。

## Windows 注意

- `win32com` 报"应用程序控制策略已阻止此文件"：换一个 Python 环境；不要擅自关闭 Smart App Control。
- Aspen 单许可证：一次一个任务；锁目录用 `ASPEN_LOCK_DIR`。
- 中文/空格路径会导致 Aspen 临时文件异常；案例目录只用 ASCII。
- 换机器/换 Python/升级 Aspen 后重跑 `probe`。

## 许可

本仓库未声明开源许可证；使用、分发前请确认所在组织的要求与 `skills/` 内各 skill 的许可声明。