# 案例模板

新建案例：

```bat
python tools\new_case.py 20261127-ng-flash "案例标题"
```

旧办法 `xcopy /E /I cases\_template cases\20261127-ng-flash` 也可用。

- 目录名必须 **ASCII**（`YYYYMMDD-ascii-slug`）；中文标题写在 `requirements.md` 里。
- 把用户原始文件放进 `inputs/`，只读，永不修改。
- 依次创建/使用：`requirements.md` → `model_plan.md`（设计侧）→ `work/`（临时）→ `model/`（最终）→ `results/` → `report.md`。
- `work/` 不进 git、不交付；交付只看 `model/`、`results/`、`report.md`。