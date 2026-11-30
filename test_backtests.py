import math
import unittest
from datetime import date, timedelta

import backtest
import backtest_marches


class BacktestAuditFixTests(unittest.TestCase):
    def test_market_backtest_matches_active_decay_and_team_goal_shifts(self):
        self.assertEqual(backtest_marches.CURRENT["decay"], 0.95)
        day = date(2026, 1, 1)
        history = [
            {"date": day - timedelta(days=i + 1), "venue": "home", "gf": 1, "ga": 1}
            for i in range(6)
        ]
        home = backtest_marches.profile(history, "home", day, backtest_marches.CURRENT)
        away = backtest_marches.profile(history, "away", day, backtest_marches.CURRENT)
        self.assertEqual(home["venue_n"], 6)
        self.assertEqual(away["venue_n"], 0)
        probs = backtest_marches.estimate(home, away)
        raw_home15 = 1 - math.exp(-((home["gf"] + away["ga"]) / 2)) * (
            1 + (home["gf"] + away["ga"]) / 2
        )
        self.assertAlmostEqual(probs["home15"], min(max(raw_home15 + 0.05, 0), 0.95))

    def test_baseline_rate_is_learned_from_separate_reference_rows(self):
        reference = [
            {"market": "home", "hit": 1.0},
            {"market": "home", "hit": 1.0},
            {"market": "away", "hit": 0.0},
        ]
        evaluated = [
            {"market": "home", "hit": 0.0},
            {"market": "away", "hit": 1.0},
        ]
        self.assertAlmostEqual(backtest.baseline_brier(evaluated, reference), 1.0)


if __name__ == "__main__":
    unittest.main()
