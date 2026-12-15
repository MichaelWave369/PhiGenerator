"""R4 study acceptance checks."""
import unittest

from phigenerator.control import supervisor_rpm
from phigenerator.reserve import INPUT_KEY, reserve_rpm, run_study
from phigenerator.safety import supervise


class ReserveStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = run_study()

    def test_target_uses_only_current_request_and_keeps_guard(self):
        self.assertEqual(reserve_rpm(900), supervisor_rpm(1350))
        self.assertEqual(reserve_rpm(2160), 3000)
        self.assertFalse(supervise(reserve_rpm(2160), temperature_c=25, power_w=2160, age_s=0).shutdown)
        self.assertTrue(supervise(reserve_rpm(2410), temperature_c=25, power_w=2410, age_s=0).shutdown)

    def test_matched_grid_is_unique_and_reproducible(self):
        self.assertEqual(self.study, run_study())
        cases = self.study["cases"]
        self.assertEqual(len({(c["profile"], c["response_s"], c["battery_enabled"], c["overhead_w"])
                              for c in cases}), 48)
        self.assertEqual(sum(len(c["runs"]) for c in cases), 144)
        self.assertNotIn("cases", run_study(include_cases=False))

    def test_fault_counts_full_demand_and_refuses_ranking(self):
        faults = [c for c in self.study["cases"] if c["profile"] == "overload_control"]
        self.assertEqual(len(faults), 12)
        for case in faults:
            for run in case["runs"].values():
                self.assertEqual(run["admitted_seconds"], 30)
                self.assertEqual(run["shutdown"], {"second_zero_based": 30, "reason": "power_envelope"})
                self.assertEqual(run["energy_j"]["demand"], 30 * 420 + 2410 + 59 * 900)
                self.assertGreaterEqual(run["energy_j"]["unserved"], 2410 + 59 * 900)
            for result in case["outcomes"].values():
                self.assertEqual(result["less_unserved"], "not_comparable")
                self.assertEqual(result[INPUT_KEY], "not_comparable")

    def test_independent_energy_and_comparison_checks(self):
        for case in self.study["cases"]:
            for run in case["runs"].values():
                energy = run["energy_j"]
                accounted = sum(energy[key] for key in (
                    "served", "generator_loss", "battery_loss", "curtailed", "battery_final"
                )) - energy["battery_initial"]
                self.assertAlmostEqual(energy["mechanical_input"], accounted, places=5)
            candidate = case["runs"]["reserve"]
            for ref, outcome in case["outcomes"].items():
                a, b = case["runs"][ref], candidate
                x, y = a["energy_j"], b["energy_j"]
                eligible = (a["shutdown"] is None and b["shutdown"] is None
                            and a["admitted_seconds"] == b["admitted_seconds"] == a["requested_seconds"]
                            and all(abs(x[key] - y[key]) <= 0.001
                                    for key in ("unserved", "battery_initial", "battery_final")))
                delta = y["mechanical_input"] - x["mechanical_input"]
                expected = ("tie" if abs(delta) <= 0.001 else "reserve" if delta < 0 else ref)
                self.assertEqual(outcome[INPUT_KEY], expected if eligible else "not_comparable")
