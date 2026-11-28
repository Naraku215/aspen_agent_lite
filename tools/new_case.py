#!/usr/bin/env python
"""Create a case folder with the fixed contract.

    python tools/new_case.py 20261127-ng-flash "天然气加压闪蒸"

Creates:
    cases/<id>/{requirements.md, inputs/, work/, model/, results/}

The case id must be ASCII: YYYYMMDD-lowercase-slug. Aspen dislikes non-ASCII
paths; put the Chinese title in requirements.md.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "cases" / "_template"
CASE_RE = re.compile(r"^\d{8}-[a-z0-9][a-z0-9-]*$")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case_id", help="YYYYMMDD-lowercase-slug, ASCII only")
    ap.add_argument("title", nargs="?", default="", help="中文标题（写进 requirements.md）")
    args = ap.parse_args()

    cid = args.case_id
    if not cid.isascii() or not CASE_RE.fullmatch(cid):
        print(f"FAIL: case id 必须形如 20261127-ng-flash（ASCII、小写、无空格）：{cid!r}")
        return 2
    dest = ROOT / "cases" / cid
    if dest.exists():
        print(f"FAIL: 已存在：{dest}")
        return 2

    for sub in ("inputs", "work", "model", "results"):
        (dest / sub).mkdir(parents=True)

    req = (TEMPLATE / "requirements.md").read_text(encoding="utf-8")
    if args.title:
        req = req.replace("- 案例标题：", f"- 案例标题：{args.title}", 1)
    (dest / "requirements.md").write_text(req, encoding="utf-8")

    (dest / "README.md").write_text(
        "# 案例\n\n"
        f"- id: `{cid}`\n"
        "- 顺序：`requirements.md` → `model_plan.md`（aspen-model-plan 起草 + lint + 确认）"
        " → `work/`（临时）→ `model/` + `results/` → `report.md`。\n"
        "- 临时文件只进 `work/`；交付只看 `model/`、`results/`、`report.md`。\n",
        encoding="utf-8",
    )

    print(f"created: {dest}")
    print("next: 用 aspen-model-plan 起草 model_plan.md，然后")
    print(f"  python .qoder/skills/aspen-model-plan/scripts/lint_plan.py cases/{cid}/model_plan.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())