#!/usr/bin/env python3
"""model_plan.md 离线检查器（stdlib-only，无第三方依赖）。

用法:
    python scripts/lint_plan.py path/to/model_plan.md [--quiet]

输出逐项 PASS / FAIL / WARN，退出码 0 表示无 FAIL。
检查的是设计契约的结构与一致性，不判断工艺方案本身的好坏。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PASS, FAIL, WARN = "PASS", "FAIL", "WARN"
RESULTS: list[tuple[str, str, str]] = []
PASSES: list[str] = []

SECTION_KEYWORDS = {
    1: ("任务目标",),
    2: ("组分",),
    3: ("物性",),
    4: ("进料",),
    5: ("模块",),
    6: ("拓扑",),
    7: ("循环",),
    8: ("冻结",),
    9: ("假设",),
}

BLOCK_TYPES = {
    "mixer", "fsplit", "heater", "heatx", "compr", "pump", "valve",
    "flash2", "flash3", "decanter", "radfrac", "dstwu", "distl", "extract",
    "consep", "rstoic", "requil", "rgibbs", "ryield", "rcstr", "rplug",
    "fluidbed", "crusher", "classifier", "crystallizer", "granulator",
    "dryer", "ccd", "cyclone", "esp", "fabfl", "cffilter", "cfuge",
    "filter", "electrolyzer", "sep", "sep2", "mcompr", "mheatx",
}
PRESSURE_RAISERS = {"pump", "compr", "mcompr"}

METHODS = [
    "PENG-ROB", "PR-BM", "RK-SOAVE", "BK10", "CHAO-SEA", "NRTL-RK", "NRTL",
    "UNIQUAC", "WILSON", "ELECNRTL", "POLYNRTL", "STEAMNBS", "IAPWS-95",
    "SR-POLAR", "PSRK", "PR-WS", "PRMHV2", "IDEAL",
]
EOS_METHODS = {"PENG-ROB", "PR-BM", "RK-SOAVE", "BK10", "CHAO-SEA", "SR-POLAR", "PSRK"}

BASIS_SET = {"MOLE-FRAC", "MASS-FRAC", "MOLE-FLOW", "MASS-FLOW"}

VALID_UNITS = {
    "c", "k", "bar", "atm", "pa", "kpa", "mpa", "kmol/hr", "kmol/h",
    "kg/hr", "kg/h", "kg/s", "kmol/s", "kw", "w", "kj", "mj", "kcal/hr",
    "m3/hr", "m3/h", "m3/s", "m", "mm", "kg/m3", "kg/cum", "%", "mol%",
    "t/hr", "t/d", "a", "v", "hr",
}
UNIT_REQUIRED = {
    "TEMP", "PRES", "PRES1", "PTOP", "PBOT", "DUTY", "HEATIN", "POWER",
    "DELP", "VOL", "VOLUME", "LENGTH", "DIAM", "AREA", "BED_MASS",
    "BED_PDROP", "DES_PDROP", "PDROP", "MOLE_FLOW", "MASS_FLOW", "FLOW",
    "EXTENT", "BASIS_D", "BASIS_B", "CURRENT", "MIN_TAPP", "TAMB",
    "WIDTH", "HEIGHT", "CAKE_THICK", "PROD_FLOW", "PROD_RATE", "RES_TIME",
    "SOL_RES_TIME", "FILT_TIME", "HT_PLATE", "LEN_PLATE", "DIAM_DRUM",
    "LEN_CYL", "PRES_HOT", "PRES_COLD", "T_EST",
}
COUNT_KEYS = {
    "NSTAGE", "NSTAGES", "NTUBE", "NPLATE", "NBAGS", "NCELLS", "NSTACKS",
    "NCELL_BOTTOM", "NCELL_DILUTE", "NUM_CHANNEL", "MODULE_NUM",
    "FEED_STAGE", "PROD_STAGE", "NO_PHASE", "NPHASE",
}
DIMENSIONLESS_KEYS = {
    "RR", "BASIS_RR", "BASIS_BR", "SEFF", "PEFF", "MEFF", "EFF", "DEFF",
    "CONV", "RECOVL", "RECOVH", "FRAC", "VFRAC", "SOLID_SPLIT",
    "FLUID_SPLIT", "SHARPNESS", "MOISTURE", "YIELD", "COEF", "COEF1",
    "PRATIO", "AN_FD_RATIO", "OPT_EXT_CONV", "SPEC_OPT", "OPT_SPEC",
    "TYPE", "PUMP-TYPE", "CALC_MODE", "MODE", "MODEL", "METHOD",
    "GROWTH_MODEL", "CLASS_CHAR", "DRYER_TYPE", "FLOW_DIR", "MOIST_BASIS",
    "CELL_TYPE", "CONDENSER", "REBOILER", "ALGORITHM", "KEY_CID", "SALT",
    "SOL_METHOD", "OPT_PSD", "OPSETNAME", "PHASE", "IPHASE", "MODEL_TYPE",
    "MODEL_SCOPE",
}


def add(level: str, cid: str, msg: str) -> None:
    RESULTS.append((level, cid, msg))


def check(cond: bool, cid: str, msg: str, level: str = FAIL) -> bool:
    if cond:
        PASSES.append(cid)
    else:
        add(level, cid, msg)
    return cond


def parse_tables(text: str) -> list[dict]:
    tables: list[dict] = []
    cur = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|") and len(s) > 2:
            cells = [c.strip() for c in s.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            if cur is None:
                cur = {"header": cells, "rows": []}
                tables.append(cur)
            else:
                cur["rows"].append(cells)
        else:
            cur = None
    return tables


def col_index(header: list[str], *needles: str) -> int | None:
    for i, h in enumerate(header):
        for n in needles:
            if n in h:
                return i
    return None


def cell(row: list[str], idx: int | None) -> str:
    if idx is None or idx >= len(row):
        return ""
    return row[idx].strip()


def find_sections(lines: list[str]) -> dict[int, tuple[str, str]]:
    marks = []
    rx = re.compile(r"^##\s*§\s*(\d+)\s*(.*)$")
    for i, line in enumerate(lines):
        m = rx.match(line)
        if m:
            marks.append((i, int(m.group(1)), m.group(2)))
    sections = {}
    for j, (i, num, title) in enumerate(marks):
        end = marks[j + 1][0] if j + 1 < len(marks) else len(lines)
        sections[num] = (title, "\n".join(lines[i + 1:end]))
    return sections


def lint_text(text: str) -> tuple[int, int]:
    RESULTS.clear()
    PASSES.clear()
    lines = text.splitlines()

    # ---- 头部与变更记录 ----
    first_h2 = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
    header = "\n".join(lines[:first_h2])
    for key in ("版本", "日期", "状态", "执行侧"):
        check(re.search(rf"\|\s*{key}\s*\|", header) is not None,
              "H1", f"头部缺少「{key}」行")
    cl_start = next((i for i, l in enumerate(lines) if l.startswith("## ") and "变更记录" in l), None)
    if cl_start is None:
        add(FAIL, "H2", "缺少「## 变更记录」")
    else:
        cl_end = next((i for i in range(cl_start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        cl_text = "\n".join(lines[cl_start:cl_end])
        tabs = parse_tables(cl_text)
        rows = tabs[0]["rows"] if tabs else []
        check(len(rows) >= 1, "H2", "变更记录为空（至少一行 v1）")

    # ---- 章节 ----
    sections = find_sections(lines)
    for num, kws in SECTION_KEYWORDS.items():
        sec = sections.get(num)
        if sec is None:
            add(FAIL, "SKEL", f"缺少章节 §{num}")
        elif kws and not any(k in sec[0] for k in kws):
            add(WARN, "SKEL", f"§{num} 标题未含关键词 {kws[0]}")
    check(len(sections) == 9, "SKEL", f"章节数 {len(sections)}，应为 9")

    # ---- 占位符残留 ----
    ph = re.findall(r"YYYY-MM-DD|<[^<>\n]{1,20}>|T=_|P=_,", text)
    check(not ph, "PLACEHOLDER", f"模板占位符未填: {ph[:5]}")

    # ---- 执行细节泄漏 ----
    leaks = []
    for pat, label in (
        (r"\\Data\\", "COM 节点路径"),
        (r"set_value\(", "COM 工具调用"),
        (r"add_block\(", "建模脚本调用"),
    ):
        if re.search(pat, text):
            leaks.append(label)
    check(not leaks, "NOEXEC", f"plan 出现执行侧细节: {leaks}")
    check("默认 MOLE-FLOW" not in text, "NOEXEC",
          "出现隐含默认写法「默认 MOLE-FLOW」，应显式声明基准", level=WARN)

    sec = lambda n: sections.get(n, ("", ""))[1]  # noqa: E731

    # ---- §1 量级锚 ----
    s1 = sec(1)
    check("量级锚" in s1, "S1", "§1 缺少「量级锚」")
    check(re.search(r"\d+(?:\.\d+)?\s*(?:kmol/hr|kg/hr|kW|kJ|C\b|bar\b|%|mol%)", s1) is not None,
          "S1", "§1 量级锚缺少数值+单位")

    # ---- §2 组分表 ----
    s2 = sec(2)
    t2 = next((t for t in parse_tables(s2) if col_index(t["header"], "组分") is not None
               and col_index(t["header"], "数据库ID") is not None), None)
    if t2 is None:
        add(FAIL, "S2", "§2 缺少组分表（列：组分/数据库ID/标签/角色）")
    else:
        i_comp = col_index(t2["header"], "组分")
        i_db = col_index(t2["header"], "数据库ID", "数据库")
        i_tag = col_index(t2["header"], "标签")
        i_role = col_index(t2["header"], "角色")
        bad = []
        n_comp = 0
        for row in t2["rows"]:
            comp = cell(row, i_comp)
            if not comp or comp.startswith("（") or comp.startswith("("):
                continue
            n_comp += 1
            db = re.split(r"[（(]", cell(row, i_db))[0].strip()
            tag = re.split(r"[（(]", cell(row, i_tag))[0].strip()
            if not re.fullmatch(r"[A-Z][A-Z0-9\-]*", db or ""):
                bad.append(f"{comp}: 数据库ID「{db}」非大写数据库名")
            if len(tag) > 8:
                bad.append(f"{comp}: 标签「{tag}」超过 8 字符")
            if not cell(row, i_role):
                bad.append(f"{comp}: 角色为空")
        check(n_comp >= 1, "S2", "§2 无有效组分行")
        check(not bad, "S2", "§2 行问题: " + "; ".join(bad[:6]))
    check(any(k in s2 for k in ("杂质", "惰性", "无（", "无(")),
          "S2", "§2 缺少杂质/惰性行（无则显式写「无」）")

    # ---- §3 物性方法与可达性 ----
    s3 = sec(3)
    method = next((m for m in METHODS if m in s3), None)
    check(method is not None, "S3", "§3 未给出可识别的物性方法")
    check("BIP" in s3 and ("二元" in s3 or "BINARY" in s3.upper()),
          "S3", "§3 缺少关键二元对 BIP 核查清单")
    check(any(k in s3 for k in ("可达性", "共沸", "上限")),
          "S3", "§3 缺少可达性上限结论")
    if method in EOS_METHODS:
        if re.search(r"(有共沸|存在共沸|共沸[：:]\s*有)", s3):
            add(FAIL, "S3-AZEOTROPE", f"体系有共沸但物性方法 {method} 为 EOS，必须用活度系数模型")
        elif "共沸" in s3 and not any(k in s3 for k in ("无共沸", "不形成共沸")):
            add(WARN, "S3-AZEOTROPE", f"提到共沸且方法为 {method}，确认「无共沸」结论有依据")

    # ---- §4 进料基准 ----
    s4 = sec(4)
    t4 = next((t for t in parse_tables(s4) if col_index(t["header"], "组成基准") is not None), None)
    if t4 is None:
        add(FAIL, "S4-SCHEMA", "§4 缺少组成基准/总量基准列")
    else:
        i_comp = col_index(t4["header"], "组成基准")
        i_totb = col_index(t4["header"], "总量基准")
        i_total = col_index(t4["header"], "总流量", "总量(")
        i_t = col_index(t4["header"], "T ")
        i_p = col_index(t4["header"], "P ")
        i_mix = col_index(t4["header"], "各组分")
        if i_mix is None:
            i_mix = len(t4["header"]) - 1
        h_t = cell([t4["header"][i_t]] if i_t is not None else [], 0) if i_t is not None else ""
        h_p = cell([t4["header"][i_p]] if i_p is not None else [], 0) if i_p is not None else ""
        check(re.search(r"\(\s*(C|K)\s*\)", h_t) is not None,
              "S4-UNIT", f"§4 温度列头缺单位（当前「{h_t}」）")
        check(re.search(r"\(\s*(bar|atm|Pa|kPa|MPa)\s*\)", h_p) is not None,
              "S4-UNIT", f"§4 压力列头缺单位（当前「{h_p}」）")
        feed_rows = [r for r in t4["rows"] if cell(r, i_comp) and not cell(r, i_comp).startswith("（")]
        check(len(feed_rows) >= 1, "S4", "§4 无进料行")
        for row in feed_rows:
            name = cell(row, 0) or "FEED"
            cb = cell(row, i_comp).upper()
            tb = cell(row, i_totb).upper()
            if cb not in BASIS_SET:
                add(FAIL, "S4-BASIS", f"{name}: 组成基准「{cb}」不在 {sorted(BASIS_SET)}")
                continue
            if tb not in {"MOLE-FLOW", "MASS-FLOW"}:
                add(FAIL, "S4-BASIS", f"{name}: 总量基准「{tb}」应为 MOLE-FLOW/MASS-FLOW")
            comps = {m.group(1): float(m.group(2))
                     for m in re.finditer(r"([A-Za-z][A-Za-z0-9\-]*)\s*=\s*(-?\d+(?:\.\d+)?)", cell(row, i_mix))}
            if not comps:
                add(FAIL, "S4-COMP", f"{name}: 未解析到组分=值")
                continue
            total_txt = cell(row, i_total)
            m_total = re.search(r"-?\d+(?:\.\d+)?", total_txt)
            total = float(m_total.group(0)) if m_total else None
            if cb.endswith("-FRAC"):
                if total is None or total <= 0:
                    add(FAIL, "S4-TOTAL", f"{name}: 分数基准必须给显式正总流量")
                s = sum(comps.values())
                if abs(s - 1.0) > 1e-3:
                    add(FAIL, "S4-SUM", f"{name}: 分数之和 {s:.4f} ≠ 1")
            else:
                s = sum(comps.values())
                if total is None:
                    add(FAIL, "S4-TOTAL", f"{name}: 流量基准必须给总流量")
                elif abs(s - total) / max(abs(total), 1e-9) > 1e-3:
                    add(FAIL, "S4-SUM", f"{name}: 组分流量和 {s:.4f} ≠ 总流量 {total:.4f}")

    # ---- §5 模块表 ----
    s5 = sec(5)
    t5 = next((t for t in parse_tables(s5) if col_index(t["header"], "模块") is not None
               and col_index(t["header"], "类型") is not None), None)
    blocks: dict[str, str] = {}
    if t5 is None:
        add(FAIL, "S5-SCHEMA", "§5 缺少模块表（列：模块/类型/规定/参数）")
    else:
        i_name = col_index(t5["header"], "模块")
        i_type = col_index(t5["header"], "类型")
        i_spec = col_index(t5["header"], "规定")
        i_param = col_index(t5["header"], "参数", "关键字")
        check(i_spec is not None, "S5-SCHEMA", "§5 缺少「物理规定」列")
        bad_spec, bad_type, bad_unit = [], [], []
        for row in t5["rows"]:
            name = cell(row, i_name)
            if not name:
                continue
            btype = cell(row, i_type)
            blocks[name.upper()] = btype.strip().lower()
            if btype.strip().lower() not in BLOCK_TYPES:
                bad_type.append(f"{name}: 未知类型「{btype}」")
            if not cell(row, i_spec) or cell(row, i_spec) in {"—", "-", "/"}:
                bad_spec.append(f"{name}: 未写物理规定")
            ptxt = cell(row, i_param)
            if not ptxt:
                bad_unit.append(f"{name}: 参数为空")
                continue
            if "无量纲" in ptxt:
                continue
            for m in re.finditer(
                r"([A-Za-z][A-Za-z0-9_\-\+]*)\s*=\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*([A-Za-z%][A-Za-z0-9%/\.\-]*)?",
                ptxt,
            ):
                key = m.group(1).upper()
                val = float(m.group(2))
                unit = (m.group(3) or "").lower()
                if key in DIMENSIONLESS_KEYS or key in COUNT_KEYS:
                    continue
                if key in UNIT_REQUIRED:
                    if unit in VALID_UNITS or abs(val) < 1e-12:
                        continue
                    bad_unit.append(f"{name}: {key}={m.group(2)}{(' ' + m.group(3)) if m.group(3) else ''} 缺单位")
                elif unit and unit not in VALID_UNITS:
                    bad_unit.append(f"{name}: {key}={m.group(2)} 单位「{m.group(3)}」不在已知集")
        check(not bad_type, "S5-TYPE", "§5 类型问题: " + "; ".join(bad_type[:6]), level=WARN)
        check(not bad_spec, "S5-SPEC", "§5 规定问题: " + "; ".join(bad_spec[:6]))
        check(not bad_unit, "S5-UNIT", "§5 单位问题: " + "; ".join(bad_unit[:6]))

    # ---- §6 拓扑与压力 ----
    s6 = sec(6)
    check("连线清单" in s6, "S6", "§6 缺少连线清单")
    missing = [b for b in blocks if b not in s6.upper()]
    check(not missing, "S6-COVER", f"§6 未出现 §5 模块: {missing[:8]}")
    prof_line = next((l for l in s6.splitlines() if "压力剖面" in l), "")
    segs = []
    for seg in prof_line.split("→"):
        m = re.search(r"([A-Za-z][A-Za-z0-9_\-]*)\s+(\d+(?:\.\d+)?)", seg)
        if m:
            segs.append((m.group(1), float(m.group(2))))
    if len(segs) < 2:
        add(WARN, "S6-PRESS", "压力剖面未解析出 ≥2 个节点")
    else:
        inv = []
        for (n0, p0), (n1, p1) in zip(segs, segs[1:]):
            if p1 > p0 + 1e-9:
                btype = blocks.get(n1.upper(), "")
                if btype not in PRESSURE_RAISERS:
                    inv.append(f"{n0} {p0:g} → {n1} {p1:g}（{n1} 为 {btype or '未知'}）")
        check(not inv, "S6-PRESS", "压力倒挂/无泵升压: " + "; ".join(inv[:4]))

    # ---- §7 循环 ----
    s7 = sec(7)
    has_recycle = bool(re.search(r"(循环|↩|RECYCLE|回\s+[A-Z])", s6.upper()))
    if has_recycle:
        check(bool(re.search(r"(tear|撕裂)", s7, re.I)), "S7", "有循环但 §7 未给 tear 流股")
        check(bool(re.search(r"(初值|估计|估算)", s7)), "S7", "§7 缺少 tear 初值估计", level=WARN)
    else:
        check(bool(re.search(r"(不适用|无循环|无.*循环)", s7)) or bool(re.search(r"(tear|撕裂)", s7, re.I)),
              "S7", "无循环时 §7 应写「无循环物流，本节不适用」或给 tear 说明", level=WARN)

    # ---- §8 冻结边界 ----
    s8 = sec(8)
    for kw in ("冻结", "允许", "变更请求"):
        check(kw in s8, "S8", f"§8 缺少「{kw}」段落")

    # ---- §9 假设与限制 ----
    s9 = sec(9)
    check("假设" in s9, "S9", "§9 缺少假设")
    check("限制" in s9, "S9", "§9 缺少限制", level=WARN)
    body9 = [l for l in s9.splitlines() if l.strip().startswith(("-", "*"))]
    check(len(body9) >= 2, "S9", "§9 条目少于 2 条", level=WARN)

    # ---- 汇总 ----
    fails = sum(1 for lvl, _, _ in RESULTS if lvl == FAIL)
    warns = sum(1 for lvl, _, _ in RESULTS if lvl == WARN)
    return fails, warns


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="model_plan.md 离线检查器")
    ap.add_argument("plan", help="model_plan.md 路径")
    ap.add_argument("--verbose", "-v", action="store_true", help="同时列出通过的检查项")
    args = ap.parse_args(argv)

    path = Path(args.plan)
    if not path.is_file():
        print(f"[FAIL] FILE 文件不存在: {path}")
        return 2
    text = path.read_text(encoding="utf-8")
    fails, warns = lint_text(text)

    print(f"PLAN LINT — {path}")
    if args.verbose:
        for cid in PASSES:
            print(f"[PASS] {cid}")
    for level, cid, msg in RESULTS:
        print(f"[{level}] {cid} {msg}")
    result = "PASS" if fails == 0 else "FAIL"
    print(f"RESULT: {result} ({fails} fail, {warns} warn, {len(PASSES)} pass)")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())