import math
import unittest

import bot_btts


class BttsCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.home = {
            "gf": 1.5,
            "ga": 1.2,
            "btts": 0.70,
            "over15": 0.80,
            "venue_n": 3,
        }
        self.away = {
            "gf": 1.4,
            "ga": 1.3,
            "btts": 0.70,
            "over15": 0.80,
            "venue_n": 3,
        }

    def test_btts_probability_is_calibrated_downward_and_clamped(self):
        lambda_home, lambda_away, probabilities = bot_btts.estimate(
            self.home, self.away
        )
        p_home = 1 - math.exp(-lambda_home)
        p_away = 1 - math.exp(-lambda_away)
        raw = 0.75 * p_home * p_away + 0.25 * 0.70

        self.assertAlmostEqual(
            probabilities["btts"],
            raw + bot_btts.BTTS_CALIBRATION_OFFSET,
            places=8,
        )
        self.assertGreaterEqual(probabilities["btts"], 0.01)
        self.assertLessEqual(probabilities["btts"], 0.99)

    def test_calibration_does_not_change_other_markets(self):
        lambda_home, lambda_away, probabilities = bot_btts.estimate(
            self.home, self.away
        )

        self.assertAlmostEqual(
            probabilities["home"], 1 - math.exp(-lambda_home), places=8
        )
        self.assertAlmostEqual(
            probabilities["away"], 1 - math.exp(-lambda_away), places=8
        )


if __name__ == "__main__":
    unittest.main()
