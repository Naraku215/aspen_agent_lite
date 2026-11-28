#!/usr/bin/env python
"""System self-check: structure, references, examples, offline tests. No Aspen needed.

    python tools/verify_system.py

Exit 0 only if every check passes. It never starts Aspen and never writes into
the skills; subprocesses run with -B so no __pycache__ is left behind.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
results: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    results.append((bool(ok), name, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8", errors="replace")


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([PY, "-B", *args], cwd=ROOT, env=ENV,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def main() -> int:
    required = [
        "AGENTS.md", "README.md", "VERSION", "CHANGELOG.md",
        "templates/report.md",
        "cases/_template/README.md", "cases/_template/requirements.md",
        "examples/README.md",
        "docs/architecture.md", "docs/outputs.md", "docs/install.md",
        "docs/decision-record.md", "docs/sync.md", "docs/refactor-plan.md",
        "tools/verify_system.py", "tools/new_case.py", "tools/check_case.py",
        ".qoder/skills/aspen-model-plan/SKILL.md",
        ".qoder/skills/aspen-model-plan/assets/model_plan-template.md",
        ".qoder/skills/aspen-model-plan/scripts/lint_plan.py",
        ".qoder/skills/aspen-plus-simulation/SKILL.md",
        ".qoder/skills/aspen-plus-simulation/scripts/check_model.py",
        ".qoder/skills/aspen-plus-simulation/tests/test_offline.py",
        ".qoder/skills/aspen-plus-simulation/evals/check.py",
        ".qoder/skills/aspen-plus-simulation/evals/evals.json",
    ]
    for rel in required:
        check((ROOT / rel).is_file(), f"exists: {rel}", str(ROOT / rel))

    # Skill frontmatter names match directory names.
    for skill in ("aspen-model-plan", "aspen-plus-simulation"):
        text = read(f".qoder/skills/{skill}/SKILL.md")
        fm = text.split("---", 2)[1] if text.startswith("---") else ""
        check(f"name: {skill}" in fm, f"frontmatter name: {skill}", fm[:80])

    # No absolute user paths inside the copied skills.
    patterns = [r"[A-Za-z]:\\Users\\", r"[A-Za-z]:/Users/", r"D:\\aspen_agent", r"D:/aspen_agent"]
    hits: list[str] = []
    for p in (ROOT / ".qoder/skills").rglob("*"):
        if p.suffix.lower() in {".py", ".md", ".json"}:
            t = p.read_text(encoding="utf-8", errors="replace")
            if any(re.search(pat, t) for pat in patterns):
                hits.append(str(p.relative_to(ROOT)))
    check(not hits, "no absolute user paths in skills", ", ".join(sorted(set(hits))[:5]))

    # No runtime artifacts inside the copied skills (root .git is allowed after the user inits).
    bad: list[str] = []
    for p in (ROOT / ".qoder/skills").rglob("*"):
        if p.name in {"__pycache__", ".pytest_cache", "aspen_lock.log", "outputs", ".git"}:
            bad.append(str(p.relative_to(ROOT)))
    check(not bad, "no runtime artifacts in skills", ", ".join(sorted(set(bad))[:5]))

    # Every relative reference in the design SKILL.md exists.
    design = read(".qoder/skills/aspen-model-plan/SKILL.md")
    refs = {r for r in re.findall(r"`((?:references|assets|examples)/[^`]+)`", design) if "*" not in r}
    missing = [r for r in sorted(refs) if not (ROOT / ".qoder/skills/aspen-model-plan" / r).exists()]
    check(not missing, "design SKILL.md references exist", ", ".join(missing))
    check("handoff.md" not in design, "no dead handoff.md reference")

    # Report template contract.
    report = read("templates/report.md")
    missing_sections = [f"## {i}." for i in range(1, 9) if f"## {i}." not in report]
    check(not missing_sections, "report has sections 1-8", ", ".join(missing_sections))
    check("checks/preflight" not in report and "checks-output" not in report,
          "report has no stale checks/ references")
    check("model/audit.json" in report, "report references model/audit.json")

    # Entry contract.
    agents = read("AGENTS.md")
    for gate in ("G1 设计闸", "G2 执行闸", "G3 交付闸"):
        check(gate in agents, f"AGENTS has {gate}")
    for token in ("cases/<YYYYMMDD-ascii-slug>", "work/", "inputs/", "model/", "results/"):
        check(token in agents, f"AGENTS path contract: {token}")

    # Design examples lint.
    for ex in ("cumene-plan.md", "ng-flash-plan.md"):
        r = run([".qoder/skills/aspen-model-plan/scripts/lint_plan.py",
                 f".qoder/skills/aspen-model-plan/examples/{ex}"])
        check(r.returncode == 0, f"design lint: {ex}", (r.stdout + r.stderr)[-200:])

    # Execution offline tests (no Aspen).
    r = run([".qoder/skills/aspen-plus-simulation/tests/test_offline.py"])
    check(r.returncode == 0, "execution offline tests", (r.stdout + r.stderr)[-300:])

    fails = [r for r in results if not r[0]]
    print(f"\nRESULT: {'PASS' if not fails else 'FAIL'} "
          f"({len(results) - len(fails)} pass, {len(fails)} fail)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())