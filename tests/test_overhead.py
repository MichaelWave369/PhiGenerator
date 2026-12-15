import json
import subprocess
import sys
import unittest

from phigenerator.overhead import INPUT_KEY, run_study
from phigenerator.scenarios import run_scenario
from phigenerator.sensitivity import run_sweep


class OverheadTests(unittest.TestCase):
    def test_exact_reference_speed_and_overload(self):
        kwargs = {"battery_enabled": False, "initial_rpm": 3000, "response_s": 1}
        nominal = run_scenario("overload", 120, "baseline", **kwargs)
        changed = run_scenario("overload", 120, "baseline", overhead_w=100, **kwargs)
        self.assertEqual(changed["admitted_seconds"], 20)
        self.assertEqual(changed["shutdown"], nominal["shutdown"])
        self.assertEqual(changed["energy_j"]["speed_overhead"], 2000)
        for key in ("mechanical_input", "generator_loss"):
            self.assertAlmostEqual(changed["energy_j"][key] - nominal["energy_j"][key], 2000)
        self.assertEqual(changed["energy_j"]["served"], nominal["energy_j"]["served"])
        for invalid in (1001, -1, float("nan"), True):
            with self.assertRaises(ValueError):
                run_scenario("steady", 1, "baseline", overhead_w=invalid, **kwargs)

    def test_study_has_paired_invariant_and_reproduced_crossover(self):
        report = run_study()
        self.assertEqual(report["run_count"], 540)
        levels = report["levels"]
        self.assertEqual(levels[0]["sweep"], run_sweep())
        self.assertEqual([x["sweep"][INPUT_KEY]["supervisor"] for x in levels], [0, 0, 3, 26, 26])
        self.assertEqual(len(report["first_tested_supervisor_wins"]), 26)
        for level in levels[1:]:
            for before, after in zip(levels[0]["sweep"]["cases"], level["sweep"]["cases"], strict=True):
                self.assertEqual(before["outcome"]["less_unserved"], after["outcome"]["less_unserved"])
                for b, a in zip(before["runs"], after["runs"], strict=True):
                    for key in ("demand", "served", "unserved", "battery_final", "generator_output"):
                        self.assertEqual(a["energy_j"][key], b["energy_j"][key])
                    self.assertEqual(a["shutdown"], b["shutdown"])
                    self.assertAlmostEqual(a["energy_j"]["balance_error"], 0, places=5)

    def test_cli_repeatability(self):
        args = [sys.executable, "-m", "phigenerator.overhead", "--summary"]
        first = subprocess.check_output(args)
        self.assertEqual(first, subprocess.check_output(args))
        report = json.loads(first)
        self.assertEqual(report["run_count"], 540)
        self.assertNotIn("cases", report["levels"][0]["sweep"])
