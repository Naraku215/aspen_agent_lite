# 双 Skill 合并为标准化项目：重构框架与计划

> 状态：v0.1（2026-11-27）。P0–P2 已完成；D1–D5 按默认执行（可改，见 `docs/decision-record.md`）；P3 真机验收与发布待你完成。
> 边界：本仓库是新项目；`aspen-model-plan` 与 `aspen-plus-simulation` 的原目录、平台配置一律不改，只做只读复制。
> 原则：**内部编排、设定、脚本以两个 skill 为准**；本仓库只解决"入口、路径、临时文件、交付格式、可移植性"这一层。任何超出此范围的优化先问你。

---

## 1. 目标复述（我理解你要什么）

1. 两个已验证的 skill 合成**一个标准化项目**：设计侧用 `aspen-model-plan`，执行侧用 `aspen-plus-simulation`。
2. 用户把仓库克隆到自己的 agent 平台后，**打开即用**：一个明确入口、固定的产出位置、清楚的使用方法。
3. 设计侧产出 = `model_plan.md`（`aspen-model-plan` 规定）；执行侧产出 = `aspen-plus-simulation` 规定的交付物 **+** `templates/report.md` 这份最终报告。
4. 执行过程中产生的临时脚本、中间 `.bkp`、`.his`、扫描 CSV、日志等，**集中到专用目录**，不污染项目、用户输入目录和最终交付目录。
5. 原 skill、原平台配置不动；新项目独立提交、推送。

---

## 2. 现状审计（基于当前文件，不是记忆）

### 2.1 设计侧 `aspen-model-plan`（本地，无 git）

- 13 个文件：`SKILL.md`、`assets/model_plan-template.md`、2 个示例（NG flash、cumene）、7 篇参考（物性、可达性、四类块、案例库）、`scripts/lint_plan.py`、`tests/test_lint_plan.py`。
- 已验证：两个示例 lint **PASS（35/34 项，0 fail 0 warn）**；单测 **13 passed**。
- 强项：9 节契约、单位/组成/规定/压力的硬约束、设计冻结边界与变更请求、渐进披露、离线 lint。
- 缺口：`SKILL.md` 仍两次引用已删除的 `references/handoff.md`（第 50、76 行）；无 git/许可证；示例只有 plan，没有"设计→执行"的完整案例。

### 2.2 执行侧 `aspen-plus-simulation`（已安装，git 6 个提交，工作树有 1 处修改）

- 当前 `SKILL.md`（10.3 KB）已在工作树中新增"按 plan 执行"一节（+16/−4）：读 plan §1–§9、不重新设计、冻结边界、变更请求、锚点对账。**这正是两 skill 的接缝，已有现成定义。**
- 资产：6 篇参考（含新增 `gui-handoff.md`）、8 个脚本（`aspen_com / aspen_env / aspen_lock / check_model / equilibrium_check / layout_bkp / parse_rep / probe`）、2 套测试（离线 9 项 **OK** + 需 Aspen 的 selftest）、4 道自包含评测（输入 `ethanol_flash.bkp/.rep`、`rplug_missing_reac_temp.bkp`，评分器 `evals/check.py`）。
- 已标准化：无 `outputs/`；能力缓存写 `%LOCALAPPDATA%`；脚本用相对路径（`HERE`），无用户绝对路径；`.gitignore` 排除 `outputs/`、lock 日志、临时文件。
- 缺口：`scripts/aspen_lock.log` 工作树残留（已忽略，未复制）；无许可证（README 明确"保留所有权利"）；README 只给"放进 skills 目录"的通用部署说明，没有项目级入口/产出位置约定。

### 2.3 初始骨架 `aspen-workbench`

- 23 个文件；只有 `templates/report.md` 是本次明确要保留的。
- `aspen_driver.py`、`checks/`、`skills/aspen-modeling/`、`templates/plan.md`、`templates/case.example.json` 与两个 skill 重叠，且未经真实使用验证——按"以两个 skill 为准"的原则，不进入新系统主路径（见决策 D3）。
- `AGENTS.md`、`README.md`、`docs/decision-record.md` 的**结构**可复用，但内容要按两 skill 重写。

### 2.4 重叠与归属

| 能力 | 归属 | 处理 |
|---|---|---|
| 方案模板/9 节契约/lint | `aspen-model-plan` | 原样保留 |
| 物性/可达性/块设计知识（设计侧） | `aspen-model-plan/references` | 原样保留 |
| 执行工作流/六条硬约束/plan 执行 | `aspen-plus-simulation/SKILL.md` | 原样保留 |
| 执行细节/坑/配方（执行侧） | `aspen-plus-simulation/references` | 原样保留 |
| COM 驱动/必填项审计/布局/取数 | `aspen-plus-simulation/scripts` | 原样保留 |
| 最终报告 | `aspen-workbench/templates/report.md` | 保留并适配引用（D5） |
| 我加的驱动/检查/块手册/plan 模板 | workbench | 不进主路径（D3） |

---

## 3. 目标架构

### 3.1 目录树

```
aspen-agent-lite/                     # 实际仓库名（D1 已定）
├── AGENTS.md                          # 唯一入口：两条路线、三个闸门、路径契约、红线
├── README.md                          # 5 分钟上手：装什么、怎么开、产出在哪、怎么排错
├── VERSION / CHANGELOG.md
├── .gitignore
├── .qoder/
│   └── skills/
│       ├── aspen-model-plan/          # 设计侧（原样复制，handoff 断链在合并副本修）
│       └── aspen-plus-simulation/     # 执行侧（原样复制，去掉 .git/缓存/lock 日志）
├── cases/
│   └── _template/                     # 新案例模板（requirements.md + README）
├── templates/
│   └── report.md                      # 最终交付报告（本次指定）
├── examples/
│   └── README.md                      # 指向两个 skill 的示例；P2 增加完整案例
├── docs/
│   ├── architecture.md                # 两阶段契约、资产地图、为什么这么分
│   ├── outputs.md                     # 每个产物的位置与生命周期
│   ├── install.md                     # Qoder 零配置 / Claude Code / 其他 agent
│   ├── decision-record.md             # ADR
│   └── refactor-plan.md               # 本文件
└── tools/
    └── verify_system.py               # P2：结构/断链/lint/离线测试一键检查（无 Aspen）
```

### 3.2 单一入口 `AGENTS.md`

只做"路由 + 契约"，不复述两个 skill 的内部工作流：

- 三条路线：
  1. **完整任务（默认）**：`aspen-model-plan` 出 `model_plan.md` → lint + 用户确认 → `aspen-plus-simulation` 按 plan 执行 → `templates/report.md` 出报告；
  2. **只执行**：用户已有确认过的 `model_plan.md` → 直接执行；
  3. **快速任务（可选）**：无 plan 的小改参/取数 → 走执行 skill 的无 plan 路由（`process-recipes`）。
- 三个闸门：
  - G1 设计闸：plan lint PASS + 用户把状态改为"已确认"；否则不许执行；
  - G2 执行闸：`run()` trusted + `check_model.py` 无 error + 结果与 plan §1 锚点对账；
  - G3 交付闸：`model/`、`results/`、`report.md` 齐全 + 原件哈希未变 + 假设/限制清单完整。
- 路径契约（见 3.3）、红线（见 3.5）、命令（相对仓库根）。

### 3.3 案例目录与产出位置（固定契约）

```
cases/<YYYYMMDD-ascii-slug>/          # 目录名必须 ASCII（Aspen 对中文路径不友好）
├── requirements.md                   # 用户输入/需求（只读）
├── model_plan.md                     # 设计侧产出（vN，状态 已确认，lint PASS）
├── inputs/                           # 用户原始 .bkp/.inp/.rep（只读，永不修改）
├── work/                             # 全部临时：脚本、中间 .bkp、.his、扫描、日志、锁（不进 git）
├── model/                            # 最终模型：work.bkp、work.inp、work.rep、result.json
├── results/                          # CSV/XLSX/图
└── report.md                         # 最终报告（templates/report.md）
```

- **中间产物只进 `work/`**：执行 skill 生成的建模/扫描脚本、`_*.def`、`*.his`、中间 `.bkp`、`layout_bkp` 输出、`evals` 工作区、锁，全部放这里。
- **最终交付只读 `model/` + `results/` + `report.md`**；报告不引用 `work/` 里的临时文件。
- `inputs/` 只读；`model/work.bkp` 是工作副本，`check_model.py --expect-sha256` 核对原件未被改。
- 锁目录：`ASPEN_LOCK_DIR=cases/<id>/work/lock`（跨案例共享时用 `%LOCALAPPDATA%\aspen-skill\lock`）；探测缓存保持在 `%LOCALAPPDATA%`，不进仓库。

### 3.4 Skill 安装与发现

- **Qoder**：仓库根 `.qoder/skills/` 自动发现，零配置。
- **Claude Code / 其他**：`docs/install.md` 提供复制/junction 到 `.claude/skills` 或用户级目录的命令；不硬编码平台路径。
- 不在仓库里放绝对路径、不在脚本里写死盘符；两个 skill 已满足（已核查）。

### 3.5 红线

1. 原 skill 与平台配置只读；所有改动只发生在新仓库。
2. 两个 skill 的脚本/参考**原样保留**；只允许四类改动（均需你确认）：handoff 断链、report 模板引用、锁/临时路径约定、`.gitignore`。
3. 任何写入不得落在 `.qoder/skills/`、`templates/`、`docs/`、`examples/`、`inputs/` 或用户目录。
4. plan 不写 COM 路径/建模脚本（设计 skill lint 已拦）；执行侧不为了凑结果改设计。
5. 单 Aspen 席位；ASCII 工作目录；单实例。

---

## 4. 需要你拍板的决策（默认项已给建议）

| # | 决策 | 建议 | 备选 |
|---|---|---|---|
| D1 | 仓库名/位置 | `aspen-agent-lite`（已落到该目录） | — |
| D2 | skill 放哪 | `.qoder/skills/` 为唯一真源（Qoder 零配置），其他平台用 `docs/install.md` 复制 | 根 `skills/` + 安装脚本 |
| D3 | workbench 的 driver/checks/自写 skill/plan 模板 | **不进主路径**（与两 skill 重叠、未验证）；可留 `attic/` 或删除 | 保留为可选扩展 |
| D4 | `handoff.md` 断链 | **删掉两处引用**，改指向执行 skill 的「按 plan 执行」一节（单一真源） | 补写一页 `references/handoff.md` |
| D5 | `templates/report.md` 里的检查引用 | 保留全部 8 节结构，只把 `checks/preflight.py`/`pytest checks/` 改成 `check_model.py`/`tests/test_offline.py`（否则新系统里指向不存在的东西） | 保持原文不动，另加系统页说明 |
| D6 | 许可证 | 暂不发许可证（保持"保留所有权利"）或 MIT；推送前你定 | — |
| D7 | 示例 | P2 增加一个**完整案例**：乙醇-水闪蒸（用执行 skill 的 eval 输入）从 requirements→plan→执行→report，另保留两个纯设计示例 | 只保留 plan 示例 |
| D8 | 锁/临时目录 | 案例内 `work/lock`；跨案例用 `%LOCALAPPDATA%` | 全部用 `%LOCALAPPDATA%` |
| D9 | 是否加"元 skill"入口 | 不加；根 `AGENTS.md` 就是入口，避免第三层编排 | 加一个 30 行的 `aspen-modeling-system` skill 只做路由 |

---

## 5. 分阶段计划

### P0 骨架与资产搬迁（本轮已做大部分）

- 新仓库 + `.qoder/skills/` 两份**原样复制**（不含 `.git`、`__pycache__`、`.pytest_cache`、`aspen_lock.log`、`outputs/`）。
- `templates/report.md` 复制；`docs/refactor-plan.md`（本文件）；根 `.gitignore`、`README.md`、`AGENTS.md`、`cases/_template/`。
- 验收：目录/文件数核对；复制件中无绝对用户路径；设计 lint 在复制件上 PASS；执行离线测试在复制件上 9/9；原目录 mtime/内容不变。

### P1 入口、路径与报告契约（已完成）

- 定稿 `AGENTS.md`（两条路线 + 三闸门 + 路径表 + 红线）与 `README.md`（5 分钟上手）。
- 修 handoff 断链（D4）；适配 report 模板（D5）；`docs/outputs.md`、`docs/install.md`、`docs/architecture.md`。
- 验收：设计 lint 仍 PASS；执行离线测试仍 9/9；`check_model.py` 对 fixture 能跑；路径契约与模板逐条对照，无指向不存在文件的引用。

### P2 示例、评测与系统自检（自检与工具已完成；完整示例可选）

- 完整案例（D7）：`examples/ethanol-flash/`（requirements、model_plan、inputs、预期结果、report 样例）。
- `tools/verify_system.py`：检查结构、SKILL.md frontmatter、引用文件存在、示例 lint、离线测试；无 Aspen 可跑。
- 验收：`python tools/verify_system.py` 全绿；示例 plan lint PASS；离线测试 9/9。

### P3 真机联调与发布

- 你用真实 Aspen 跑一遍完整案例（或一个真实项目），验证 G1/G2/G3 和 `work/` 不污染。
- 修接缝；定许可证（D6）；你 `git init` / commit / push；打 v1 tag。
- 验收：一个案例从 requirements 到 report 全链路可复现；原 skill 目录未变。

---

## 6. 风险与对策

| 风险 | 对策 |
|---|---|
| 复制后两 skill 交叉引用失效 | P1 修 handoff；`tools/verify_system.py` 做断链检查 |
| report 模板指向已淘汰的 checks | D5 适配；报告里只引用 `model/`、`results/`、`work/` 之外的稳定产物 |
| 临时文件污染 | `work/` + `.gitignore` + AGENTS 红线；锁目录用 `ASPEN_LOCK_DIR`；探测缓存出仓库 |
| 中文/空格路径导致 Aspen 失败 | 案例目录强制 ASCII；需求标题写在 `requirements.md` 内 |
| 单席位冲突 | `aspen_lock.py` + AGENTS 规定一次一个案例；GUI 与批量不并行 |
| 许可证缺失 | 发布前由你定；默认不发许可证 |
| 两个 skill 后续各自升级 | 新仓库是快照；根 `CHANGELOG.md` 记录同步的版本/提交，升级时 diff 复制 |

---

## 7. 本轮已完成与下一步

- 已完成：P0（复制与骨架）、P1（入口/路径/报告/文档/补丁）、P2 的自检工具（`verify_system.py` 45/45、`new_case.py`、`check_case.py`）。
- 下一步（P3，由你执行）：真机跑一个案例验证 G1–G3 与 `work/` 隔离；确认/调整 D1–D5；定许可证；`git init` / commit / push；可选补一个完整示例。