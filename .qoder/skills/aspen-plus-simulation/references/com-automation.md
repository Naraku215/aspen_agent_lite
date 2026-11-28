# 用 COM 驱动 Aspen Plus

本文件不写死版本结论。**先跑 `scripts/probe_aspen_com.py`**，它把当前机器可用的通道写进缓存；`aspen_com.py` 按用途选通道。下面写的是与版本无关的流程和踩过的坑。

## 1. 通道：先探测，再选择

| 通道 | 判断依据 | 用途 |
|---|---|---|
| `batch` | 能建文档、加组分/块、运行、保存，不要求窗口 | 批量建模、扫参、回归。优先进程内 ProgID（Dispatch 更快） |
| `gui` | `Visible=True` 后出现真实窗口 | 用户要“开着 GUI 看”、人工检查、生成流程图 |
| `inp` | `InitFromFile2` 能打开并运行 .inp | .inp 导入。实测通常只有进程外通道可行 |

`probe` 同时记录耗时和失败阶段。缓存路径：`%LOCALAPPDATA%\aspen-skill\capabilities.json`。Aspen 升级、换 Python、换机器、或调用突然失败时重跑 `probe_aspen_com.py`。**不要从文档里抄 ProgID**；V11 和 V15 的可用项就不同。

## 2. 标准流程

```text
探测 → 取得种子 .bkp → 复制到工作目录 → COM 打开 → 改输入 → Run2
     → check_model 审计 → 读结果/导出 .rep/读警告 → SaveAs → 关闭释放许可证
```

种子 .bkp 的来源：

1. 用户已有 .bkp：**复制一份**再用，原文件不动。
2. 手写 .inp：用 `model-building.md` §1 的模板，新版 Aspen 可通过 `inp` 通道直接导入并另存；旧版本可能只能人工在 GUI 里打开一次。
3. 纯 COM 从空白搭：`add_components / add_block / connect`，反应式用 `add_reaction`。适合小流程；大流程逐个节点写很啰嗦。

`.inp` 的通道差异（2026-11 在 V15 上实测，仅作示例，不是通用结论）：

| 通道 | 打开 .inp |
|---|---|
| 进程内 `Apwn.Document.IP*` | 失败：`Unable to open file`，留下几 KB 残缺 .bkp |
| 进程外 `Apwn.Document.41.0` | 成功：`InitFromFile2`、运行、另存均正常 |
| 独立命令行引擎 | 可能报 licensing error（取决于许可证配置） |

`Export(4, path)` 能把任意 .bkp 导出为 .inp。改动前后各导一份做 diff，是核对“改了哪些输入”最快的办法；它也是给 `inp` 通道准备测试文件的最可靠方式（用目标机器上的 Aspen 自己导出的 .inp，不要手写语法去猜）。

## 3. 必须知道的坑

| 坑 | 现象 | 对策 |
|---|---|---|
| 空白文档默认英制 | `InitNew2` 后 25 被当成 25 °F，1 当成 1 psia，流量按 lbmol/hr | 先 `set_units('MET')`。空白文档只有 ENG/MET/SI；MET 是 K、atm、kmol/hr、cal/sec，没有 METCBAR |
| 同一单位集里单位不同 | MET 下热负荷是 cal/sec，压缩机轴功 `WNET` 是 kW | 每个量都用 `unit()` 确认，不要整套套一个系数 |
| 组分名不在数据库 | 运行报 `MW MISSING FOR COMPONENT`，结果缺该组分 | 用数据库名/分子式（`METHANOL`、`H2O`、`CO2`）；`run()['missing_properties']` 会抓 |
| 凭记忆写关键字 | 被拒，或被接受但没生效 | `options(路径)` 读合法值，`tree` 看节点名，不要猜 |
| 一个进程只能开一个文档 | `Close()` 后同进程再 Dispatch 报 “operation not supported” | 每个模型/每批工况一个子进程 |
| 读到旧结果 | .bkp 带保存时的结果；改输入不运行，读到的还是旧值 | 取数前一律 `run()` |
| 只开一个许可证席位 | 脚本崩了没 Close，GUI 打不开 | `with Aspen(...)`；前后 `aspen_lock.py` 排队；异常时结束 Python 进程 |
| `.def`/`.his` 落在当前目录 | 目录被临时文件污染，警告可能串味 | 每个任务用自己的工作目录；仓库内工具会切到临时目录。不要删除你无法确认归属的 `.his` |
| 进程外遗留进程 | 任务管理器多一个 `AspenPlus.exe` | 先确认不是用户的 GUI；只结束自己启动且确认无窗口的进程 |
| 某些 .bkp 让引擎向控制台打印诊断 | stdout 混入目录列表等噪声 | 需要干净输出时在子进程里跑 COM（`check_model.py` 已这样做），或忽略非 `RESULT` 行 |
| `SuppressDialogs` | 运行中弹框可能挂住脚本 | 打开后设为 1（驱动已处理） |
| Control Panel 消息 | `Export(6)` 的 .cpm 在 COM 下为空 | 用 `warnings()` 读 `.his`；要在 `Close()` 前读 |
| `Visible` | 进程内设置可能不报错也不出窗口（V15），旧版本可能直接抛异常 | 不要用进程内做 GUI；`Aspen(..., visible=True)` 自动选 `gui` 通道 |

## 4. 运行状态与导出

`\Data\Results Summary\Run-Status\Output\UOSSTAT2`：

| 值 | 含义 |
|---|---|
| 8 | 正常完成 |
| 10 | 完成但有警告 |
| 其他 | 无结果或失败；读 `warnings()` 和 .rep 的 PROBLEM STATUS |

`doc.Export(code, path)`，路径不带扩展名：1 → .bkp，2 → .rep，3 → .sum，4 → .inp，6 → .cpm（COM 下常为空）。

`run()` 返回 `status_code / status / trusted / errors / missing_properties / seconds / model_sha256`。`trusted=True` **只表示运行层没有错误、没有缺物性**，不表示 GUI 必填项完整。交付前跑：

```bash
python scripts/check_model.py work.bkp --json
```

它检查 RPlug 的 `REAC_TEMP`（漏填时 Aspen 会退回入口温度，仍给状态 8）、RadFrac 的级数/进料级/压力、RStoic 的转化率、空块、物性方法等，并核对源文件哈希未变。

## 5. 常用节点路径

| 量 | 路径 |
|---|---|
| 物流输入温度/压力 | `\Data\Streams\<S>\Input\TEMP\MIXED`、`...\PRES\MIXED` |
| 物流组分流量 | `\Data\Streams\<S>\Input\FLOW\MIXED\<组分>` |
| 物流出口摩尔分数 | `\Data\Streams\<S>\Output\MOLEFRAC\MIXED\<组分>` |
| 物流总摩尔流量/出口温度 | `...\Output\MOLEFLMX\MIXED`、`...\Output\TEMP_OUT\MIXED` |
| HEATER/RSTOIC 热负荷 | `\Data\Blocks\<B>\Output\QCALC` |
| HEATX 热负荷 | `...\Output\HX_DUTY` |
| FLASH2 气相分率 | `...\Output\B_VFRAC` |
| HEATER 设定 | `...\Input\TEMP`、`...\Input\PRES` |
| RSTOIC 转化率/系数 | `...\Input\CONV\1`；反应物 `COEF\<rxn>\<comp>\MIXED`，产物 `COEF1\...`，关键组分 `KEY_CID\<rxn>` |
| REQUIL 系数/温度 | `...\Input\COEF\<rxn>\<comp>`、`COEF1\...`（无子流股层）；`...\Input\TEMP/PRES`；出口 `V(OUT)`、`L(OUT)` |
| RGIBBS 产物指定 | `...\Input\PROD_SPEC`：`SYSTEM` / `PRODUCTS` / `PHASES` |
| RADFRAC | `NSTAGE`、`CONDENSER`、`FEED_STAGE\<stream>`、`PRES1`、`BASIS_RR`、`D:F`；结果 `COND_DUTY`、`REB_DUTY` |
| SEP 分率 | `...\Input\FRACS\<out>\MIXED\<comp>` |
| COMPR | `TYPE`、`OPT_SPEC`（先设）、`PRES`、`SEFF`；轴功 `WNET`（MET 下 kW） |
| 全局物性方法 | `\Data\Properties\Specifications\Input\GBASEOPSET` |
| 单位集 | `\Data\Setup\Global\Input\INSET`、`OUTSET` |

没把握的路径不要猜：`python aspen_com.py tree model.bkp "\Data\Blocks\R101" 3`，或 GUI 的 Variable Explorer。

## 6. 工况扫描

单输入扫描：

```bash
python aspen_com.py scan work.bkp "\Data\Blocks\R101\Input\CONV\1" 0.80 0.83 0.86 -- \
    "\Data\Blocks\R101\Output\QCALC" "\Data\Streams\SYNG\Output\MOLEFRAC\MIXED\CO"
```

多变量或要留每个工况的 .rep，自己写循环：每个点 `run()` 后 `export('rep', ...)`，再用 `parse_rep_template.py` 汇总。Aspen 自带的 Sensitivity 也能做，但 COM 循环更容易留档和复现。

## 7. 交付前检查

1. `check_model.py` 无 error；有 warning 要逐条判断。
2. `run()['trusted']` 为 True。
3. 源 .bkp 哈希与开始时一致（只改了工作副本）。
4. 五项自查（`model-building.md` §6）。
5. 产物齐全：工作副本 .bkp、关键 .rep、结果 CSV/Excel、`result.json`。

## 8. 流程图布局

Aspen 没有“自动排布”命令，但**无图形数据的模型第一次在可见窗口打开时，GUI 会生成默认布局**：主线水平、按 2.5 单位网格排列，支路错行（y = −2.5、−5…），物流正交走线，保存后写入 .bkp 的 `PFSVData`。

由此得到三条规则：

- **不要在已经可见的文档里连续用 COM 加块**。新建块坐标默认为 (0,0)，会叠成一堆；这是多块模型“连线一团”的常见原因。
- 先无头建好并保存，再可见打开一次并另存：

```bash
python scripts/layout_bkp.py work.bkp --out work_layout.bkp
```

- 需要出版级排版时，才自己计算坐标并注入 `PFSVData`；这属于案例脚本，不是驱动 API。注意 `# of PFS Objects` 的计数规则（包含 LEGEND），写错会让初始视图退化。

`layout_bkp.py` 只是“可见打开 → 等待 → 另存”，不会改工程输入；用工作副本，`--in-place` 才会覆盖源文件。

## 9. 什么时候还要 GUI

- `.inp` 只能人工导入（`inp` 通道不可用时）。
- 交付前人工看流程图有没有连错，或检查 GUI 状态栏的“所需输入不完整”。
- COM 整体失效，需要人工确认 Aspen 本身正常。

前两种先问用户能否自己点（通常一两分钟）；不方便时用 `gui-handoff.md` 的模板交给 computer use。