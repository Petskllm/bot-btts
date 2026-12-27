import unittest

import bot_btts


class ScorerProbabilityTests(unittest.TestCase):
    def setUp(self):
        self.player = {
            "player_name": "Test Striker",
            "minutes": 1800,
            "goals": 12,
            "shots": 55,
            "shots_on_target": 27,
        }

    def test_probability_uses_minutes_and_is_capped(self):
        result = bot_btts.scorer_probability(
            self.player,
            team_goal_lambda=1.7,
            expected_minutes=80,
            start_probability=0.95,
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["player"], "Test Striker")
        self.assertGreater(result["prob"], 0.01)
        self.assertLessEqual(result["prob"], bot_btts.SCORER_MAX_PROB)

    def test_insufficient_minutes_or_start_probability_is_rejected(self):
        self.assertIsNone(
            bot_btts.scorer_probability(
                {**self.player, "minutes": 120},
                team_goal_lambda=1.7,
                expected_minutes=80,
                start_probability=0.95,
            )
        )
        self.assertIsNone(
            bot_btts.scorer_probability(
                self.player,
                team_goal_lambda=1.7,
                expected_minutes=80,
                start_probability=0.60,
            )
        )

    def test_candidate_accepts_a_valid_api_price_without_value_filter(self):
        candidate = {"prob": 0.40}
        self.assertTrue(bot_btts.scorer_candidate_ok(candidate, 2.40))
        self.assertFalse(bot_btts.scorer_candidate_ok(candidate, None))


if __name__ == "__main__":
    unittest.main()
