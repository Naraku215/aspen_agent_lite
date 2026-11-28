# 决策记录（ADR-lite）

状态：v0.1 默认采用；用户可随时改，改后同步更新本文件与 `CHANGELOG.md`。

## ADR-001 系统外壳 + 两个 skill，不合并代码

**决定**：新仓库只提供入口、路径契约、闸门、报告；设计与执行仍是两个独立 skill。
**理由**：设计侧可离线、无 Aspen 依赖；执行侧依赖 Windows/Aspen/许可证。合并会把依赖和失败面绑在一起，也会破坏两个已验证 skill 的独立性。
**代价**：两个 skill 要分别同步；用 `docs/sync.md` 管理。

## ADR-002 Skill 内容以原样为准，只允许登记过的本地补丁

**决定**：两个 skill 原样复制；本地补丁只有两处：设计侧 `SKILL.md` 的 handoff 断链改为指向执行侧「按 plan 执行」；系统 `templates/report.md` 的检查命令/证据路径改为执行侧 `check_model.py` 与 `model/audit.json`。
**理由**：两 skill 已在真实任务中验证，重写风险大于收益；断链和模板引用是系统集成必须修的。
**代价**：上游更新时需重放补丁（`docs/sync.md`）。

## ADR-003 案例目录是唯一写入边界

**决定**：所有产物写进 `cases/<YYYYMMDD-ascii-slug>/`；`inputs/` 只读、`work/` 临时、`model/`+`results/`+`report.md` 交付。
**理由**：可复现、可审计、不污染用户目录和 skill 目录；复制到别的 agent 平台也成立。
**代价**：必须新建案例目录才能开工；目录名强制 ASCII。

## ADR-004 临时文件与锁集中管理

**决定**：脚本/中间 `.bkp`/`.his`/`_*.def`/日志/评测工作区/锁全部进 `cases/<id>/work/`；锁目录用 `ASPEN_LOCK_DIR`；探测缓存留 `%LOCALAPPDATA%`。
**理由**：Aspen 会在 CWD 写临时文件；不约束就会污染仓库和交付目录。
**代价**：每个案例要建 `work/`；`.gitignore` 必须覆盖。

## ADR-005 单入口 AGENTS.md，不做"元 skill"

**决定**：根 `AGENTS.md` 做路由与契约；不新增第三层 skill 包装两个 skill。
**理由**：两个 skill 已自带工作流；再加一层只会重复编排、增加 review 负担。
**代价**：不同 agent 平台对 `AGENTS.md` 的加载方式不同，需 `docs/install.md` 说明。

## ADR-006 最终报告固定 8 节 + `model/audit.json`

**决定**：交付报告用 `templates/report.md` 的 8 节结构；检查证据落 `model/audit.json`（不引用 `work/` 临时文件）。
**理由**：报告要能独立看懂、数字可追溯；审计证据属于交付物，不属于临时文件。
**代价**：报告模板与本系统绑定，换模板要改本 ADR。

## ADR-007 快照式同步

**决定**：本仓库记录两个上游的路径、版本/提交与本地补丁；升级时按 `docs/sync.md` 复制变更、重放补丁、跑 `tools/verify_system.py`。
**理由**：两个 skill 会继续演进；快照 + 校验比"直接引用上游"更可控。
**代价**：需要定期同步；`CHANGELOG.md` 记录每次同步的基线。