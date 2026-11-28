#!/usr/bin/env python3
"""lint_plan.py 的离线回归测试（stdlib unittest）。

运行：
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import lint_plan  # noqa: E402

NG = ROOT / "examples" / "ng-flash-plan.md"
CUMENE = ROOT / "examples" / "cumene-plan.md"
TEMPLATE = ROOT / "assets" / "model_plan-template.md"


def lint_file(path: Path) -> tuple[int, int, list[str]]:
    fails, warns = lint_plan.lint_text(path.read_text(encoding="utf-8"))
    return fails, warns, [cid for _, cid, _ in lint_plan.RESULTS]


def lint_mutated(mutator) -> tuple[int, int, list[str]]:
    text = NG.read_text(encoding="utf-8")
    mutated = mutator(text)
    assert mutated != text, "mutation 未生效"
    fails, warns = lint_plan.lint_text(mutated)
    return fails, warns, [cid for _, cid, _ in lint_plan.RESULTS]


class PositiveCases(unittest.TestCase):
    def test_ng_example_passes(self):
        fails, _, cids = lint_file(NG)
        self.assertEqual(fails, 0, cids)

    def test_cumene_example_passes(self):
        fails, _, cids = lint_file(CUMENE)
        self.assertEqual(fails, 0, cids)


class NegativeCases(unittest.TestCase):
    def test_template_placeholders_fail(self):
        fails, _, cids = lint_file(TEMPLATE)
        self.assertGreater(fails, 0)
        self.assertIn("PLACEHOLDER", cids)

    def test_missing_freeze_section(self):
        def mutate(t):
            start = t.index("## §8")
            end = t.index("## §9")
            return t[:start] + t[end:]
        _, _, cids = lint_mutated(mutate)
        self.assertIn("S8", cids)

    def test_fraction_sum_not_one(self):
        _, _, cids = lint_mutated(lambda t: t.replace("METHANE=0.85", "METHANE=0.80"))
        self.assertIn("S4-SUM", cids)

    def test_flow_basis_sum_mismatch(self):
        def mutate(t):
            return t.replace(
                "BENZENE=18, PROPENE=18, PRO-BEN=0",
                "BENZENE=18, PROPENE=18, PRO-BEN=2",
            )
        text = CUMENE.read_text(encoding="utf-8")
        mutated = mutate(text)
        self.assertNotEqual(mutated, text)
        fails, _ = lint_plan.lint_text(mutated)
        cids = [cid for _, cid, _ in lint_plan.RESULTS]
        self.assertIn("S4-SUM", cids)

    def test_pressure_inversion_without_pump(self):
        def mutate(t):
            return t.replace(
                "FEED 10 → COMP1 30 → COOL1 30 → FLASH1 30 bar",
                "FEED 10 → COOL1 30 → FLASH1 30 bar",
            )
        _, _, cids = lint_mutated(mutate)
        self.assertIn("S6-PRESS", cids)

    def test_missing_unit_on_pressure(self):
        _, _, cids = lint_mutated(lambda t: t.replace("PRES=30 bar, SEFF=0.75", "PRES=30, SEFF=0.75", 1))
        self.assertIn("S5-UNIT", cids)

    def test_com_path_leak(self):
        _, _, cids = lint_mutated(lambda t: t + "\n\\Data\\Blocks\\X\n")
        self.assertIn("NOEXEC", cids)

    def test_missing_composition_basis_column(self):
        _, _, cids = lint_mutated(lambda t: t.replace("| 组成基准 |", "| 组成 |"))
        self.assertIn("S4-SCHEMA", cids)

    def test_component_label_too_long(self):
        _, _, cids = lint_mutated(
            lambda t: t.replace("| 甲烷 | METHANE | METHANE |", "| 甲烷 | METHANE | METHANEXY |")
        )
        self.assertIn("S2", cids)

    def test_missing_bip_checklist(self):
        _, _, cids = lint_mutated(lambda t: t.replace("BIP", "二元参数"))
        self.assertIn("S3", cids)

    def test_eos_method_with_azeotrope(self):
        _, _, cids = lint_mutated(
            lambda t: t.replace("无共沸", "存在共沸（乙醇-水 ~95.6 wt%）", 1)
        )
        self.assertIn("S3-AZEOTROPE", cids)


if __name__ == "__main__":
    unittest.main(verbosity=2)