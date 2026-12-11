# Aspen 建模系统（aspen-agent-lite）

让 AI agent 帮你做 Aspen Plus 流程模拟。你用中文把需求写清楚，agent 先写出一份**建模方案**给你确认；你确认之后，它才去建模型、跑计算、整理结果和报告。

它适合**会用 Aspen、但不想把时间花在重复操作上**的工艺工程师：点鼠标、填参数、反复调收敛这些事交给 agent；流程怎么定、物性方法选得对不对、结果可不可信，由你来判断。

## 它是怎么工作的

整个过程分三步。每一步结束时有一个检查点，要你点头才进入下一步。

| 步骤 | 做什么 | 产出 | 你需要做的事 |
|---|---|---|---|
| 1. 写建模方案 | agent 读你的需求，写出方案：流程怎么搭、物性方法选哪个、每台设备的关键参数、预期结果的数量级 | `model_plan.md` | 逐节阅读并确认。不同意就直接告诉 agent 改 |
| 2. 建模并计算 | agent 打开 Aspen，按方案搭流程、填参数、运行；跑不通时自己诊断调整 | `model/` 里的模型文件 | 等待。agent 如果需要改方案，会先来问你 |
| 3. 出报告 | agent 整理物料衡算、能量衡算等结果 | `results/` 和 `report.md` | 核对关键数字，决定是否接受 |

每一步都有自动检查：方案检查、模型必填项检查、交付物完整性检查。任何一项不通过，agent 都不应该宣布"完成"。

## 你需要准备什么

- 一台 Windows 电脑，装有 Aspen Plus，并且有可用的许可证。本项目在 Aspen Plus V15 上使用过，其他版本没有系统验证过。
- Python 3.10 或更高版本，并安装 `pywin32`。
- 一个 AI agent 平台，见下一节。

检查 Python 是否可用（在仓库根目录打开命令行）：

```bat
python -c "import sys; print(sys.executable); import win32com.client; print('COM OK')"
python -m pip install -r skills\aspen-plus-simulation\requirements.txt
```

## 选择 agent 平台

**推荐使用编程向 agent：Qoder、Claude Code、Codex。**

本项目要靠 agent 运行 Python 脚本来建模型、做检查、取结果，并且要读取仓库根目录的 `AGENTS.md` 来了解工作规则。编程向 agent 这两件事都能直接做到。

WorkBuddy 这类办公型 agent 也能读取本项目的 skill 文档，但通常不能顺畅地运行命令行脚本，所以使用体验差一些，部分自动检查可能需要你手动运行。

## 安装

1. 把仓库下载到一个**纯英文路径**，例如 `D:\projects\aspen-agent-lite`。Aspen 处理中文路径时容易出错。

   ```bat
   git clone git@github.com:Naraku215/aspen_agent_lite.git
   ```

2. 把两个 skill 注册到你的 agent 平台。以 Qoder 为例，在仓库根目录打开 PowerShell 执行：

   ```powershell
   New-Item -ItemType Directory -Force .qoder\skills | Out-Null
   New-Item -ItemType Junction -Path ".qoder\skills\aspen-model-plan" -Target "$PWD\skills\aspen-model-plan"
   New-Item -ItemType Junction -Path ".qoder\skills\aspen-plus-simulation" -Target "$PWD\skills\aspen-plus-simulation"
   ```

   Claude Code 把上面三行里的 `.qoder\skills` 换成 `.claude\skills` 即可。Codex 和其他平台的接法见 [docs/install.md](docs/install.md)。

3. 做一次自检。第一条不需要 Aspen，第二条会连接本机的 Aspen，各需要十几秒到一分钟：

   ```bat
   python tools\verify_system.py
   python skills\aspen-plus-simulation\scripts\probe_aspen_com.py
   ```

   两条都没有报错就可以开始使用了。

## 完整走一遍

下面以"天然气加压闪蒸"为例。

**第 1 步：新建案例并填写需求**

```bat
python tools\new_case.py 20261211-ng-flash "天然气加压闪蒸"
```

这条命令会建好 `cases/20261211-ng-flash/` 目录，里面有一份 `requirements.md` 模板。打开它，把需求填进去：原料的温度、压力、流量、组成，要达到的指标，已知的约束。不清楚的地方写"待确认"。如果有设计任务书、PFD、已有的 Aspen 文件，放进 `cases/20261211-ng-flash/inputs/`。

案例目录名只能用英文和数字，中文名称写在 `requirements.md` 里。

**第 2 步：让 agent 写建模方案**

在 agent 对话框里输入：

> 按 aspen-model-plan 为 cases/20261211-ng-flash 起草 model_plan.md。需求在 cases/20261211-ng-flash/requirements.md，有不确定的地方先问我。

agent 会写出 `cases/20261211-ng-flash/model_plan.md`，有时会向你提问。请逐节阅读，重点看流程结构、物性方法和主要设备的参数，这些决定了结果对不对。

**第 3 步：确认方案**

方案没有问题后，告诉 agent：

> model_plan.md 我已确认，把状态改为"已确认"。按 aspen-plus-simulation 执行，完成后用 templates/report.md 生成 report.md。

在你确认之前，agent 不会开始建模。执行过程中，agent 如果认为必须修改方案，会先提出变更请求，你同意后它才继续。

**第 4 步：验收**

agent 报告完成后，在仓库根目录运行：

```bat
python tools\check_case.py cases\20261211-ng-flash --confirmed --delivery
```

全部通过后，打开 `cases/20261211-ng-flash/report.md` 看结果。

## 只做小改动

如果只是改一个已有模型的参数、取一组数据或者扫几个工况，不需要写方案。把 Aspen 文件放进案例的 `inputs/`，然后直接告诉 agent 要做什么，例如：

> cases/20261211-repipe/inputs/base.bkp 是已有模型。把闪蒸罐压力从 68 bar 改到 60 bar，重新计算，把气液两相的流量和组成整理成表格放进 results/。

## 结果放在哪里

```
cases/<案例名>/
├── requirements.md   # 你填写的需求
├── model_plan.md     # 建模方案
├── inputs/           # 你提供的原始文件，不会被修改
├── work/             # agent 工作过程中的临时文件，不用管
├── model/            # 最终的 Aspen 模型和运行记录
├── results/           # 表格数据
└── report.md         # 最终报告
```

你只需要看 `report.md`、`results/` 和 `model/`。报告里的每个数字都注明了来源，没有验证过的内容单独列在"未验证"一栏。

## 使用时要注意

- **agent 说"完成"不等于结果可靠。** 请以 `check_case.py` 全部通过为准，并自己判断关键结果在工艺上是否合理。
- **一次只让 agent 跑一个 Aspen 任务。** 多个任务同时运行会争抢许可证。
- **案例目录只用英文路径。**

## 目录说明

| 路径 | 内容 |
|---|---|
| `AGENTS.md` | 给 agent 看的工作规则：使用顺序、检查点、文件存放位置 |
| `skills/aspen-model-plan/` | 写建模方案用的 skill |
| `skills/aspen-plus-simulation/` | 建模和计算用的 skill |
| `templates/report.md` | 报告模板 |
| `cases/` | 所有案例，每个案例一个子目录 |
| `examples/` | 示例方案和练习模型 |
| `docs/` | 安装方法、系统架构、产出说明 |
| `tools/` | 新建案例、交付检查、系统自检三个工具 |

想先了解方案长什么样，可以看 `examples/` 里列出的两个示例：`skills/aspen-model-plan/examples/ng-flash-plan.md` 和 `skills/aspen-model-plan/examples/cumene-plan.md`。

## 常见问题

- **提示 `win32com` 被系统策略阻止**：换一个 Python 环境再试，不要关闭 Windows 的安全策略。
- **连接不上 Aspen**：重新运行 `probe_aspen_com.py`，把输出发给 agent，让它排查。
- **结果明显不合理**：先核对 `requirements.md` 里的单位和进料数据，再告诉 agent 哪里不对。不要为了让结果好看而修改方案。

## 许可

本仓库未声明开源许可证；使用、分发前请确认所在组织的要求。
