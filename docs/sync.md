# 上游同步

## 基线（v0.1.0，2026-11-27）

| skill | 上游路径 | 基线 |
|---|---|---|
| `aspen-model-plan` | `D:\aspen_agent_mcp\aspen-model-plan` | 本地目录（无 git），文件修改时间 2026-11-26；13 个文件 |
| `aspen-plus-simulation` | `C:\Users\HP\.qoder\skills\aspen-plus-simulation` | git HEAD `4c4adaa`（"Remove project-specific example and residual session context"）+ 工作树 `SKILL.md` 的「按 plan 执行」修改 |

复制时排除：`.git/`、`__pycache__/`、`.pytest_cache/`、`scripts/aspen_lock.log`、`outputs/`、`tests/baseline.*.json`、`.zip/.bmp` 等运行时/私有产物。

## 本地补丁（上游没有，属于本系统）

1. `.qoder/skills/aspen-model-plan/SKILL.md`
   - `- 变更请求格式与回执对齐见 references/handoff.md。` → 指向执行侧 `../aspen-plus-simulation/SKILL.md` 的「按 plan 执行」。
   - 渐进披露表里的 `references/handoff.md` 行同样改为执行侧。
   - 原因：上游已删除 `references/handoff.md`，但 SKILL.md 仍引用；执行侧已承接交接契约。
2. `templates/report.md`（本系统新增，不是上游文件）
   - 检查证据指向 `model/audit.json` 与执行侧 `check_model.py`，不再引用 workbench 的 `checks/`。

**除上述两处，skill 文件内容未改。**

## 同步步骤

1. 对比上游与本仓库 `.qoder/skills/<name>/`（`git diff` 或文件哈希）；只复制变更文件。
2. 复制时仍排除 `.git/`、缓存、lock 日志、`outputs/`、baseline、私有案例。
3. 重放"本地补丁"两条（若上游已自带等价内容，则删除对应补丁）。
4. 跑：

```bat
python tools\verify_system.py
```

要求全绿：结构、断链、示例 lint、离线测试。
5. 更新 `CHANGELOG.md`（新基线、上游提交/日期、补丁变化），必要时升 `VERSION`。
6. 不要修改上游目录；所有改动只发生在本仓库。