# aspen-plus-simulation

面向工艺工程师的 Aspen Plus 自动化技能：用已安装的 Aspen 建立、运行、诊断化工流程模拟，做物料/能量衡算、换热与压缩负荷、反应/精馏/闪蒸计算；支持修改已有 `.bkp`、COM 批量扫参、`.inp` 导入、`.rep` 取数，以及 Cantera/CEA/手算复核。

**定位：工程师监督下的 AI 辅助建模与复核助手。** 已知模型改参/重算稳定（L1）；给定完整设计基准可以搭小模型并交付（L2 有条件）；不做自主流程综合（L3）、优化（L4）或无人值守（L5）。不适用于 HYSYS 油气/动态项目，也不替代工艺专业的方案判断。

## 环境要求

- Windows + 目标机器上安装的 Aspen Plus（版本不限，能力由探测决定）。
- Python 3.10+，必须能 `import win32com.client`。核心只依赖 `pywin32`：

```bat
python -c "import sys; print(sys.executable); import win32com.client; print('COM OK')"
python -m pip install -r requirements.txt
```

- 可选：Cantera 3.x（仅 `scripts/equilibrium_check.py` 需要）；openpyxl/Excel 由具体任务自行安装。
- 仿真工作目录用纯 ASCII 路径；`.rep` 按 `latin-1` 读取。
- 如果 `win32com` 导入报“应用程序控制策略已阻止此文件”，换一个 Python 环境，或在征得用户同意后处理 Windows Smart App Control；不要擅自关闭安全策略。

## 部署

把仓库放到宿主的技能目录（例如 `%USERPROFILE%\.claude\skills\aspen-plus-simulation`，或 Qoder 的 `~/.qoder/skills/aspen-plus-simulation`）。技能由 `SKILL.md` 加载，脚本按路径运行，不需要安装成 Python 包。

## 快速开始

```bat
python scripts\probe_aspen_com.py       :: 首次/升级后：写能力缓存
python tests\test_offline.py            :: 不碰 Aspen，约 1 秒
python tests\selftest_com.py            :: 需 Aspen + 许可证，约 5–10 分钟
```

`probe` 会分别测试：

| 通道 | 用途 |
|---|---|
| `batch` | 无窗口建模、扫参、回归（优先进程内 ProgID） |
| `gui` | 用户要“开着 GUI 看”、生成流程图（进程外 + Visible） |
| `inp` | `.inp` 导入并运行（通常只有进程外可行） |

结果缓存到 `%LOCALAPPDATA%\aspen-skill\capabilities.json`。Aspen 升级、换 Python、换机器或调用失败时重跑探测。不要从文档里抄 ProgID。

## 结构

| 路径 | 说明 |
|---|---|
| `SKILL.md` | Agent 入口：任务路由、工作流、六条硬约束、交付格式 |
| `references/process-recipes.md` | 新工艺七步（核心单元 + 三类锚点）、甲烷化陷阱、各工艺配方、验证状态 |
| `references/model-building.md` | `.inp` 模板、物性方法、反应器选型、收敛排错、良性警告、五项自查 |
| `references/com-automation.md` | 通道选择、标准流程、坑表、节点路径、扫描、流程图布局 |
| `references/cross-validation.md` | Aspen 与 Cantera/CEA/Fluent/HTRI/手算的分工与记录格式 |
| `references/report-extraction.md` | `.rep/.sum/.his` 格式与取数 |
| `references/gui-handoff.md` | COM 不可用/必须人工看 GUI 时的任务书模板 |
| `scripts/aspen_env.py` | 能力缓存（探测写入，驱动读取） |
| `scripts/probe_aspen_com.py` | 全矩阵探测：建模、运行、保存、Visible、`.inp`、耗时 |
| `scripts/aspen_com.py` | 薄驱动：打开/新建、读写节点、运行、导出、警告、扫描、反应 |
| `scripts/check_model.py` | 必填项审计（RPlug `REAC_TEMP`、RadFrac、RStoic 等）+ 源文件 SHA-256；`--require` 查交付缺件，`--expect-sha256` 核对原件 |
| `scripts/layout_bkp.py` | 可见打开一次，生成规整流程图并另存 |
| `scripts/parse_rep_template.py` | `.rep` → CSV，或按名称取数 |
| `scripts/equilibrium_check.py` | Cantera 理想气体平衡锚点（可选依赖） |
| `scripts/aspen_lock.py` | 单席位排队锁，记录 run-id/PID/主机 |
| `tests/selftest_com.py` | 10 个模型、14 条断言的 Aspen 回归；支持 `--record`/`--baseline` |
| `tests/test_offline.py` | 纯离线测试：数字格式、`.rep` 解析、锁、缓存、ProgID 排序 |
| `evals/` | 4 道自包含评测 + 输入 + 评分器 `check.py` |

仓库只保留运行、知识和测试所需的文件；私有项目输入、案例产物和历史审计不随仓库分发。

## 测试与评测

**回归**：`tests/selftest_com.py` 从空白文档搭 10 个小模型，默认断言是物理范围（例如 SMR 转化率 0.70–0.82、甲烷化陷阱 CH₄ 0.40–0.55），因此换版本也有意义。需要精确回归时：

```bat
python tests\selftest_com.py --record baseline.json
python tests\selftest_com.py --baseline baseline.json
```

**评测**：`evals/evals.json` 有 4 道自包含题（闪蒸灵敏度、`.rep` 取数、RPlug 必填项审计、甲烷化决策），输入在 `evals/inputs/`，评分：

```bat
python evals\check.py flash <workspace>
```

评测不依赖外部私有文件：4 道题自带输入和评分器，干净克隆即可运行。

## 设计约束

1. 能力靠探测缓存，不在文档里写死版本/ProgID；缓存不在仓库内。
2. 核心脚本只依赖标准库 + `pywin32`，不引入框架、不安装成包。
3. 交付可追溯：`run()` 返回模型 SHA-256；`check_model.py` 检查必填项和源文件未变。
4. 参考文档只写“为什么/坑”，`SKILL.md` 只写“何时做什么”。
5. 二进制产物（`.bmp`、案例截图、docx、zip）不进仓库；案例放仓库外。

## 明确不做

- 不根据一句需求自主合成流程、做多目标优化或输出保证值。
- 不把 `trusted=True` 当作 GUI 必填项完整、相态合法或设计正确。
- 不做液相 VLE 实验复核、塔板水力学、换热器详细设计或经济分析；这些交给实验、HTRI 或工艺专业。
- 不包含私有项目输入或案例产物；测试和评测只使用通用的乙醇–水等公开体系。
- 不提供多机/多任务调度；`aspen_lock.py` 是协作锁，不是安全边界。

## 许可

仓库未声明开源许可证。对外分发前请由仓库所有者确定许可证；在此之前按“保留所有权利”处理。