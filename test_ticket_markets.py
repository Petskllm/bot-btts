import unittest
from datetime import date
from unittest.mock import patch

import bot_btts


class TicketMarketTests(unittest.TestCase):
    def test_over25_is_kept_for_simple_predictions_but_excluded_from_standard_tickets(self):
        self.assertIn("over25", bot_btts.CURRENT_PUBLISHED_MARKETS)
        self.assertFalse(bot_btts.ticket_market_allowed({"market": "over25"}))
        self.assertFalse(bot_btts.ticket_market_allowed({"market": "btts"}))
        self.assertTrue(bot_btts.ticket_market_allowed({"market": "over15"}))

    def test_cymru_and_national_league_are_excluded(self):
        for league in ("Cymru Premier", "National League N / S", "National League North"):
            with self.subTest(league=league):
                fixture = {"league_name": league, "league_id": None}
                self.assertFalse(bot_btts.ticket_league_ok(fixture))

    def test_safe_and_dayfun_are_active(self):
        self.assertFalse(bot_btts.TICKET_ACTIF)
        self.assertFalse(bot_btts.MEGA_ACTIF)
        self.assertTrue(bot_btts.SAFE_ACTIF)
        self.assertTrue(bot_btts.DAYFUN_ACTIF)

    def test_safe_is_short_and_targets_a_low_combined_odds(self):
        self.assertEqual(bot_btts.SAFE_MIN_LEGS, 2)
        self.assertEqual(bot_btts.SAFE_MAX_LEGS, 3)
        self.assertEqual(bot_btts.SAFE_MIN_LEG_ODDS, 1.30)
        self.assertEqual(bot_btts.SAFE_TARGET_MIN_ODDS, 1.70)
        self.assertEqual(bot_btts.SAFE_TARGET_MAX_ODDS, 2.20)
        self.assertEqual(bot_btts.SAFE_MARKETS, ("home", "away", "over15"))
        self.assertNotIn("btts", bot_btts.SAFE_MARKETS)
        self.assertNotIn("over25", bot_btts.SAFE_MARKETS)

    def test_dayfun_requires_fifteen_real_price_legs(self):
        self.assertEqual(bot_btts.DAYFUN_MIN_LEGS, 8)
        self.assertEqual(bot_btts.DAYFUN_HARD_MIN, 8)
        self.assertEqual(bot_btts.DAYFUN_MAX_LEGS, 15)
        self.assertEqual(bot_btts.DAYFUN_SOLID_LEGS, 15)
        self.assertEqual(bot_btts.DAYFUN_MIN_PROB, 0.75)
        self.assertEqual(bot_btts.DAYFUN_MIN_LEG_ODDS, 1.20)
        self.assertEqual(bot_btts.DAYFUN_MARKETS, ("home", "away", "over15"))
        self.assertTrue(bot_btts.DAYFUN_REQUIRE_REAL_ODDS)
        self.assertEqual(bot_btts.DAYFUN_MIN_EDGE, 0.0)
        self.assertEqual(bot_btts.DAYFUN_BOOST_LEGS, 0)

    def test_dayfun_uses_only_high_reliability_markets(self):
        self.assertIn("over15", bot_btts.REAL_ODDS_MARKETS)
        self.assertIn("win_home", bot_btts.REAL_ODDS_MARKETS)
        self.assertIn("win_away", bot_btts.REAL_ODDS_MARKETS)
        self.assertNotIn("btts", bot_btts.DAYFUN_MARKETS)
        self.assertNotIn("over25", bot_btts.DAYFUN_MARKETS)
        self.assertNotIn("home15", bot_btts.DAYFUN_MARKETS)

    def test_dayfun_rejects_low_real_odds_or_missing_prices(self):
        pool = [
            ({"fixture": {"id": "low"}}, {"market": "over15", "prob": 0.75}),
            ({"fixture": {"id": "missing"}}, {"market": "home", "prob": 0.75}),
        ]
        with patch.object(bot_btts, "real_odds_for", side_effect=[{"over15": 1.19}, {}]):
            self.assertEqual(bot_btts.price_dayfun_pool(pool), [])

    def test_dayfun_accepts_real_odds_only_with_existing_value_edge(self):
        result = {"fixture": {"id": "ok"}}
        candidate = {"market": "home", "prob": 0.75, "score": 0.80}
        with patch.object(bot_btts, "real_odds_for", return_value={"win_home": 1.90}):
            priced = bot_btts.price_dayfun_pool([(result, candidate)])
        self.assertEqual(len(priced), 1)
        self.assertTrue(priced[0][1]["real"])
        self.assertEqual(priced[0][1]["odds"], 1.90)
        self.assertGreaterEqual(priced[0][1]["edge"], bot_btts.DAYFUN_MIN_EDGE)

    def _candidate_results(self, count):
        return [
            {
                "fixture": {"id": str(index), "kickoff_utc": "2026-12-09T20:00:00Z"},
                "candidates": [{"market": "over15", "prob": 0.75, "score": 0.80}],
            }
            for index in range(count)
        ]

    def _build_with_mock_prices(self, count):
        def mark_priced(pool):
            marked = []
            for result, candidate in pool:
                item = dict(candidate, odds=1.90, real=True, edge=0.14)
                marked.append((result, item))
            return marked

        with patch.object(bot_btts, "ticket_window_ok", return_value=True), \
             patch.object(bot_btts, "ticket_league_ok", return_value=True), \
             patch.object(bot_btts, "price_dayfun_pool", side_effect=mark_priced):
            return bot_btts.build_dayfun(self._candidate_results(count), now=None)

    def test_dayfun_returns_no_ticket_with_fewer_than_fifteen_qualified_matches(self):
        self.assertEqual(self._build_with_mock_prices(7), [])

    def test_dayfun_caps_the_ticket_at_fifteen_distinct_matches(self):
        legs = self._build_with_mock_prices(18)
        self.assertEqual(len(legs), 15)
        self.assertEqual(len({leg["result"]["fixture"]["id"] for leg in legs}), 15)

    def test_dayfun_selects_only_the_better_market_per_match(self):
        result = {
            "fixture": {"id": "double", "kickoff_utc": "2026-12-09T20:00:00Z"},
            "candidates": [
                {"market": "home", "prob": 0.75, "score": 0.65},
                {"market": "over15", "prob": 0.76, "score": 0.75},
            ],
        }

        def mark_priced(pool):
            return [(r, dict(c, odds=1.90, real=True, edge=0.10)) for r, c in pool]

        with patch.object(bot_btts, "ticket_window_ok", return_value=True), \
             patch.object(bot_btts, "ticket_league_ok", return_value=True), \
             patch.object(bot_btts, "price_dayfun_pool", side_effect=mark_priced):
            legs = bot_btts.build_dayfun([result] + self._candidate_results(14), now=None)
        chosen = next(leg for leg in legs if leg["result"]["fixture"]["id"] == "double")
        self.assertEqual(chosen["market"], "over15")
        self.assertEqual(len(legs), 15)

    def test_dayfun_falls_back_when_the_better_market_has_no_valid_price(self):
        result = {
            "fixture": {"id": "double", "kickoff_utc": "2026-12-09T20:00:00Z"},
            "candidates": [
                {"market": "home", "prob": 0.75, "score": 0.80},
                {"market": "over15", "prob": 0.76, "score": 0.70},
            ],
        }

        def price_only_over15(pool):
            return [
                (r, dict(c, odds=1.90, real=True, edge=0.10))
                for r, c in pool if c["market"] == "over15"
            ]

        with patch.object(bot_btts, "ticket_window_ok", return_value=True), \
             patch.object(bot_btts, "ticket_league_ok", return_value=True), \
             patch.object(bot_btts, "price_dayfun_pool", side_effect=price_only_over15):
            legs = bot_btts.build_dayfun([result] + self._candidate_results(14), now=None)
        chosen = next(leg for leg in legs if leg["result"]["fixture"]["id"] == "double")
        self.assertEqual(chosen["market"], "over15")
        self.assertEqual(len(legs), 15)

    def test_low_real_odds_are_marked_unplayable_in_messages(self):
        self.assertIn("ne pas jouer", bot_btts.odds_text(0.80, 1.15))
        self.assertIn("ne pas jouer", bot_btts.tg_odds(0.80, 1.15))
        self.assertIn("value", bot_btts.tg_odds(0.80, 1.30))

    def test_missing_prices_are_unavailable_and_ticket_total_is_hidden(self):
        fixture = {
            "id": "missing-price",
            "home_team": "Home FC",
            "away_team": "Away FC",
            "kickoff_utc": "2026-12-27T16:00:00Z",
        }
        result = {"fixture": fixture, "picks": [("home", 0.80)], "best": 0.80}
        leg = {
            "result": {"fixture": fixture},
            "market": "home",
            "prob": 0.80,
            "odds": 1.25,
            "real": False,
        }

        self.assertEqual(bot_btts.odds_text(0.80, None), "cote indisponible")
        self.assertEqual(bot_btts.tg_odds(0.80, None), "💰 cote indisponible")

        dayfun_text = "\n".join(bot_btts.extra_ticket_blocks("FUN JOURNÉE", [leg]))
        self.assertIn("cote indisponible", dayfun_text)
        self.assertIn("Cote totale indisponible", dayfun_text)
        self.assertNotIn("1,25", dayfun_text)
        self.assertNotIn("Cote totale réelle", dayfun_text)

        ticket_text = "\n".join(bot_btts.ticket_lines([leg]))
        self.assertIn("cote indisponible", ticket_text)
        self.assertIn("Cote totale indisponible", ticket_text)
        self.assertNotIn("1,25", ticket_text)

        message = bot_btts.build_light_message(
            [result], partial=False, today=date(2026, 12, 27), enrich={}
        )
        self.assertIn("cote indisponible", message)
        self.assertNotIn("cote 1,25", message)

    def test_dayfun_real_price_and_provider_are_saved_to_journal(self):
        fixture = {
            "id": "42",
            "home_team": "Home FC",
            "away_team": "Away FC",
            "league_name": "Test League",
            "kickoff_utc": "2026-12-27T16:00:00Z",
        }
        result = {
            "fixture": fixture,
            "probabilities": {"home": 0.80},
            "base": {"home": 0.80},
        }
        leg = {
            "result": {"fixture": fixture},
            "market": "home",
            "prob": 0.80,
            "odds": 1.87,
            "real": True,
        }
        saved = {}

        with patch.object(bot_btts, "read_predictions", return_value=[]), \
             patch.object(bot_btts, "write_predictions", side_effect=lambda rows: saved.update(rows=rows)), \
             patch.dict(bot_btts.ODDS_PROVIDER_BY_KEY, {("42", "win_home"): "the_odds_api"}, clear=True):
            bot_btts.write_journal(
                [result], [], date(2026, 12, 27), market_odds={("42", "home"): 1.87},
                extra_tickets={"dayfun": [leg]},
            )

        row = saved["rows"][0]
        self.assertEqual(row["odds_market"], "1.87")
        self.assertEqual(row["odds_provider"], "the_odds_api")
        self.assertEqual(row["tickets"], "dayfun")

    def test_team_over_15_markets_remain_fun_only(self):
        self.assertIn("home15", bot_btts.FUN_ONLY_MARKETS)
        self.assertIn("away15", bot_btts.FUN_ONLY_MARKETS)
        self.assertNotIn("home15", bot_btts.CURRENT_PUBLISHED_MARKETS)


if __name__ == "__main__":
    unittest.main()
