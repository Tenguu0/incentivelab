import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from incentivelab import PRESETS, SimConfig, compare_schemes, run_simulation  # noqa: E402


class TestEngine(unittest.TestCase):
    def test_deterministic_same_seed(self):
        a = run_simulation(PRESETS["mixed-attack"], "median")
        b = run_simulation(PRESETS["mixed-attack"], "median")
        self.assertEqual(a.metrics, b.metrics)
        self.assertEqual(a.rounds, b.rounds)

    def test_emission_shares_sum_to_one(self):
        r = run_simulation(PRESETS["weight-copy"], "naive_mean")
        self.assertAlmostEqual(sum(m["avg_emission_share"] for m in r.miners), 1.0, places=4)
        for row in r.rounds:
            self.assertAlmostEqual(row["attacker_share"] + row["honest_share"], 1.0, places=5)

    def test_honest_baseline_no_leakage(self):
        r = run_simulation(PRESETS["honest-baseline"], "naive_mean")
        self.assertEqual(r.metrics["attacker_emission_share"], 0.0)
        self.assertEqual(r.metrics["leakage_pp"], 0.0)

    def test_attack_leaks_under_naive_mean(self):
        for preset in ("weight-copy", "sybil-flood", "collusion-ring", "lazy-miners"):
            r = run_simulation(PRESETS[preset], "naive_mean")
            self.assertGreater(r.metrics["leakage_pp"], 1.0, preset)

    def test_robust_schemes_cut_leakage(self):
        # Median / trimmed mean must beat naive mean when a minority of
        # validators are fooled; commit-reveal must beat it on weight-copy.
        for preset in ("weight-copy", "collusion-ring", "sybil-flood"):
            rows = {r["scheme"]: r for r in compare_schemes(PRESETS[preset])}
            self.assertLess(rows["median"]["leakage_pp"], rows["naive_mean"]["leakage_pp"], preset)
            self.assertLess(rows["trimmed_mean"]["leakage_pp"], rows["naive_mean"]["leakage_pp"], preset)
        rows = {r["scheme"]: r for r in compare_schemes(PRESETS["weight-copy"])}
        self.assertLess(rows["commit_reveal"]["leakage_pp"], rows["naive_mean"]["leakage_pp"])

    def test_all_presets_all_schemes_run(self):
        for name, cfg in PRESETS.items():
            rows = compare_schemes(cfg)
            self.assertEqual(len(rows), 5, name)
            for row in rows:
                self.assertGreaterEqual(row["gini_emission"], 0.0)
                self.assertLessEqual(row["gini_emission"], 1.0)

    def test_invalid_config_rejected(self):
        with self.assertRaises(ValueError):
            run_simulation(SimConfig(honest=1), "naive_mean")
        with self.assertRaises(ValueError):
            run_simulation(PRESETS["weight-copy"], "bogus")

    def test_cli_compare_json(self):
        root = Path(__file__).resolve().parents[1]
        out = subprocess.run(
            [sys.executable, "-m", "incentivelab", "--preset", "weight-copy",
             "--compare", "--format", "json"],
            cwd=root, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout)
        self.assertEqual(len(data["schemes"]), 5)


if __name__ == "__main__":
    unittest.main()
