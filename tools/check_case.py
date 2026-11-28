#!/usr/bin/env python
"""Check a case's path contract, and optionally its delivery completeness.

    python tools/check_case.py cases/20261127-ng-flash
    python tools/check_case.py cases/20261127-ng-flash --confirmed --delivery

No Aspen needed. `--confirmed` requires model_plan.md status 已确认.
`--delivery` requires model/{work.bkp,work.inp,work.rep,result.json,audit.json},
results/ and report.md (8 sections, no work/ references).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
results: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    results.append((bool(ok), name, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case", help="案例目录，如 cases/20261127-ng-flash")
    ap.add_argument("--confirmed", action="store_true", help="要求 model_plan.md 状态为已确认")
    ap.add_argument("--delivery", action="store_true", help="要求最终交付物齐全")
    args = ap.parse_args()

    case = Path(args.case)
    if not case.is_absolute():
        case = ROOT / case
    check(case.is_dir(), "case dir exists", str(case))
    if not case.is_dir():
        return 1
    for rel in ("requirements.md", "model_plan.md"):
        check((case / rel).is_file(), f"exists: {rel}")
    for sub in ("inputs", "work", "model", "results"):
        check((case / sub).is_dir(), f"dir: {sub}/")

    plan = (case / "model_plan.md")
    if plan.is_file():
        text = plan.read_text(encoding="utf-8", errors="replace")
        check("## §1" in text and "## §9" in text, "model_plan has §1–§9")
        if args.confirmed:
            check(bool(re.search(r"状态\s*\|\s*已确认", text)) or "已确认" in text.split("## 变更记录")[0],
                  "model_plan status 已确认")

    if args.delivery:
        for rel in ("model/work.bkp", "model/work.inp", "model/work.rep",
                    "model/result.json", "model/audit.json", "report.md"):
            p = case / rel
            check(p.is_file() and p.stat().st_size > 0, f"delivery: {rel}")
        rp = case / "report.md"
        if rp.is_file():
            report = rp.read_text(encoding="utf-8", errors="replace")
            missing = [f"## {i}." for i in range(1, 9) if f"## {i}." not in report]
            check(not missing, "report has sections 1–8", ", ".join(missing))
            check("work/" not in report, "report does not reference work/")
        rj = case / "model" / "result.json"
        if rj.is_file():
            try:
                data = json.loads(rj.read_text(encoding="utf-8"))
                check(data.get("trusted") is True, "result.json trusted=true")
                check(bool(data.get("model_sha256")), "result.json has model_sha256")
            except Exception as exc:  # noqa: BLE001
                check(False, "result.json parses", str(exc))

    fails = [r for r in results if not r[0]]
    print(f"\nRESULT: {'PASS' if not fails else 'FAIL'} "
          f"({len(results) - len(fails)} pass, {len(fails)} fail)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())