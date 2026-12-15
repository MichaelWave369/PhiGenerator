from copy import deepcopy
import json
import subprocess
import sys
import unittest

from phigenerator.scenarios import run_scenario
from phigenerator.sensitivity import run_sweep, summarize_pair
from phigenerator.twin import Twin


class SensitivityTests(unittest.TestCase):
    def test_speed_step_has_hand_computed_response(self):
        self.assertEqual(Twin(rpm=0, speed_response_s=3).step(3000, 10)["rpm"], 1000)
        self.assertEqual(Twin(rpm=0, speed_response_s=1).step(3000, 10)["rpm"], 3000)
        self.assertEqual(Twin(rpm=1800, speed_response_s=9).step(2700, 10)["rpm"], 1900)
        for bad in (True, 0, float("nan"), 31):
            with self.assertRaises(ValueError):
                Twin(speed_response_s=bad)
        for bad in (True, -1, float("inf"), 3601):
            with self.assertRaises(ValueError):
                run_scenario("steady", 1, "baseline", battery_enabled=False, initial_rpm=bad)

    def test_frozen_grid_is_unique_paired_and_reproducible(self):
        report = run_sweep()
        self.assertEqual(report, run_sweep())
        self.assertEqual((report["pair_count"], report["run_count"]), (54, 108))
        cases = report["cases"]
        self.assertEqual(len({(c["profile"], c["initial_rpm"], c["response_s"], c["battery_enabled"])
                              for c in cases}), 54)
        for case in cases:
            baseline, supervisor = case["runs"]
            self.assertEqual(baseline["energy_j"]["demand"], supervisor["energy_j"]["demand"])
            self.assertEqual(baseline["energy_j"]["battery_initial"], supervisor["energy_j"]["battery_initial"])
            self.assertEqual(baseline["admitted_seconds"], 120)
            self.assertEqual(supervisor["admitted_seconds"], 120)
            for run in case["runs"]:
                self.assertLessEqual(abs(run["energy_j"]["balance_error"]), 0.000001)
        self.assertEqual(report["less_unserved"], {"baseline": 28, "supervisor": 0, "tie": 26, "not_comparable": 0})
        self.assertEqual(report["less_mechanical_input_at_matched_service_and_storage"],
                         {"baseline": 26, "supervisor": 0, "tie": 0, "not_comparable": 28})

    def test_energy_advantage_needs_matched_service_storage_and_no_fault(self):
        baseline = run_scenario("steady", 120, "baseline", battery_enabled=True)
        key = "less_mechanical_input_at_matched_service_and_storage"
        peer = deepcopy(baseline)
        peer["energy_j"]["mechanical_input"] -= 1000
        self.assertEqual(summarize_pair(baseline, peer)[key], "supervisor")
        for field in ("unserved", "battery_final", "battery_initial"):
            altered = deepcopy(peer)
            altered["energy_j"][field] += 1
            self.assertEqual(summarize_pair(baseline, altered)[key], "not_comparable")
        peer["shutdown"] = {"reason": "synthetic", "second_zero_based": 119}
        self.assertEqual(summarize_pair(baseline, peer)[key], "not_comparable")
        self.assertEqual(summarize_pair(baseline, peer)["less_unserved"], "not_comparable")

    def test_summary_cli_matches_full_report(self):
        args = [sys.executable, "-m", "phigenerator.sensitivity"]
        entire = json.loads(subprocess.check_output(args))
        summary = subprocess.check_output(args + ["--summary"])
        self.assertEqual(summary, subprocess.check_output(args + ["--summary"]))
        self.assertEqual(entire, run_sweep())
        del entire["cases"]
        self.assertEqual(json.loads(summary), entire)
