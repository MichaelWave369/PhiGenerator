import json
import math
import random
import subprocess
import sys
import unittest

from phigenerator.battery import Battery
from phigenerator.scenarios import PROFILES, compare, run_scenario


class BatteryTests(unittest.TestCase):
    def test_known_charge_discharge_and_clamps(self):
        store = Battery(capacity_j=100, stored_j=0, max_charge_w=60, max_discharge_w=60,
                        charge_efficiency=0.5, discharge_efficiency=0.8)
        flow = store.step(surplus_w=100, deficit_w=0, dt_s=0.5)
        self.assertEqual((flow.charge_w, flow.loss_j, store.stored_j), (60, 15, 15))
        flow = store.step(surplus_w=0, deficit_w=100, dt_s=0.5)
        self.assertEqual((flow.discharge_w, flow.loss_j, store.stored_j), (24, 3, 0))
        full = Battery(capacity_j=100, stored_j=95, charge_efficiency=0.5)
        flow = full.step(surplus_w=100, deficit_w=0)
        self.assertEqual((flow.charge_w, flow.loss_j, full.stored_j), (10, 5, 100))
        self.assertEqual(full.step(surplus_w=100, deficit_w=0).charge_w, 0)

    def test_invalid_flow_is_nonmutating(self):
        for changes in ({"surplus_w": 1, "deficit_w": 1}, {"surplus_w": math.nan},
                        {"surplus_w": -1}, {"deficit_w": math.inf}, {"dt_s": 0}, {"dt_s": 1.01}):
            with self.subTest(changes=changes):
                battery = Battery()
                with self.assertRaises(ValueError):
                    battery.step(**({"surplus_w": 0, "deficit_w": 0} | changes))
                self.assertEqual(battery.stored_j, 1800)
        for invalid in ({"capacity_j": 0}, {"discharge_efficiency": 0}, {"charge_efficiency": 1.1},
                        {"stored_j": 7201}, {"max_charge_w": -1}, {"capacity_j": math.inf}):
            with self.assertRaises(ValueError):
                Battery(**invalid)

    def test_seeded_flow_invariants(self):
        for seed in (4, 21, 369):
            rng, battery = random.Random(seed), Battery()
            for _ in range(1000):
                surplus, deficit = 0.0, 0.0
                if rng.randrange(2):
                    surplus = rng.uniform(0, 1000)
                else:
                    deficit = rng.uniform(0, 1000)
                before, dt_s = battery.stored_j, rng.uniform(0.1, 1)
                flow = battery.step(surplus_w=surplus, deficit_w=deficit, dt_s=dt_s)
                self.assertTrue(0 <= battery.stored_j <= battery.capacity_j)
                self.assertTrue(0 <= flow.charge_w <= min(surplus, battery.max_charge_w) + 1e-10)
                self.assertTrue(0 <= flow.discharge_w <= min(deficit, battery.max_discharge_w) + 1e-10)
                self.assertGreaterEqual(flow.loss_j, -1e-10)
                self.assertAlmostEqual(flow.charge_w * dt_s, flow.discharge_w * dt_s
                                       + flow.loss_j + battery.stored_j - before, places=9)


class ScenarioTests(unittest.TestCase):
    def test_profile_matrix_conserves_energy_from_reported_components(self):
        for profile in PROFILES:
            for steps in (1, 20, 21, 51, 120, 721):
                cases = compare(profile, steps)["runs"]
                self.assertEqual(len({r["energy_j"]["demand"] for r in cases}), 1)
                for r in cases:
                    e = r["energy_j"]
                    self.assertEqual(r["kind"], "SIMULATION_ONLY")
                    self.assertEqual(r["policy_class"], "deterministic_rules_not_ai")
                    self.assertAlmostEqual(e["mechanical_input"], e["served"] + e["generator_loss"]
                                           + e["battery_loss"] + e["curtailed"]
                                           + e["battery_final"] - e["battery_initial"], places=4)
                    self.assertAlmostEqual(e["demand"], e["served"] + e["unserved"], places=5)
                    self.assertAlmostEqual(e["battery_charge"] - e["battery_discharge"] - e["battery_loss"],
                                           e["battery_final"] - e["battery_initial"], places=5)
                    if r["battery_enabled"]:
                        self.assertTrue(0 <= r["battery_final_soc"] <= 1)
                    else:
                        self.assertIsNone(r["battery_final_soc"])

    def test_overload_never_serves_faulted_step_or_following_load(self):
        for current in compare("overload", 120)["runs"]:
            admitted = run_scenario("overload", 20, current["policy"],
                                    battery_enabled=current["battery_enabled"])
            self.assertEqual(current["shutdown"], {"second_zero_based": 20, "reason": "power_envelope"})
            self.assertEqual(current["admitted_seconds"], 20)
            for field in ("served", "generator_output", "battery_final", "battery_charge", "battery_discharge"):
                self.assertEqual(current["energy_j"][field], admitted["energy_j"][field])
            self.assertEqual(current["energy_j"]["unserved"], 42100)

    def test_surge_exposes_tradeoff_instead_of_claiming_optimality(self):
        baseline, control, baseline_buffer, control_buffer = compare("surge", 120)["runs"]
        self.assertEqual(baseline["energy_j"]["demand"], 104600)
        self.assertEqual(baseline["energy_j"]["unserved"], 0)
        self.assertEqual(baseline_buffer["energy_j"]["battery_discharge"], 0)
        self.assertLess(control_buffer["energy_j"]["unserved"], control["energy_j"]["unserved"])
        self.assertGreater(control_buffer["energy_j"]["mechanical_input"], control["energy_j"]["mechanical_input"])
        self.assertEqual(compare("surge", 120), compare("surge", 120))

    def test_cli_is_byte_repeatable_and_rejects_invalid_horizon(self):
        command = [sys.executable, "-m", "phigenerator.scenarios", "--profile", "surge"]
        a, b = (subprocess.check_output(command) for _ in range(2))
        self.assertEqual(a, b)
        self.assertEqual(json.loads(a), compare("surge", 120))
        failure = subprocess.run(command + ["--steps", "0"], capture_output=True, check=False)
        self.assertEqual(failure.returncode, 2)
        self.assertFalse(failure.stdout)
        self.assertIn(b"steps must be an integer", failure.stderr)
