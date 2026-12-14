import math
import unittest
from phigenerator.safety import Limits, supervise
from phigenerator.twin import Twin
from phigenerator.sim import run


class SafetyTests(unittest.TestCase):
    def test_clamps_target(self):
        self.assertEqual(supervise(9000, temperature_c=25, power_w=100, age_s=0).rpm_target, 3600)
    def test_nonfinite_fails_closed(self):
        for x in (math.nan, math.inf, -math.inf):
            self.assertTrue(supervise(x, temperature_c=25, power_w=100, age_s=0).shutdown)
    def test_stale_fails_closed(self):
        self.assertTrue(supervise(3000, temperature_c=25, power_w=100, age_s=2).shutdown)
    def test_overtemperature(self):
        self.assertTrue(supervise(3000, temperature_c=95, power_w=100, age_s=0).shutdown)
    def test_excess_power(self):
        self.assertTrue(supervise(3000, temperature_c=25, power_w=2401, age_s=0).shutdown)


class TwinTests(unittest.TestCase):
    def test_accounting(self):
        twin = Twin()
        for _ in range(100):
            reading = twin.step(3000, 1200)
            self.assertGreaterEqual(reading["unserved_w"], 0)
            self.assertGreaterEqual(reading["loss_w"], 0)
        self.assertAlmostEqual(twin.energy_input_j, twin.energy_output_j + twin.energy_loss_j, places=7)
    def test_invalid_values(self):
        for args in ((3000, -1, 1), (3000, 100, 0), (math.nan, 100, 1)):
            with self.assertRaises(ValueError):
                Twin().step(*args)
    def test_determinism(self):
        self.assertEqual(run(120, "supervisor"), run(120, "supervisor"))
    def test_energy_bounds(self):
        for policy in ("baseline", "supervisor"):
            r = run(120, policy)
            self.assertLessEqual(r["served_j"], r["demand_j"])
            self.assertLessEqual(r["output_j"], r["input_j"])
            self.assertAlmostEqual(r["input_j"], r["output_j"] + r["loss_j"], places=3)
            self.assertEqual(r["kind"], "SIMULATION_ONLY")


if __name__ == "__main__":
    unittest.main()
