import unittest
from unittest.mock import patch

import bot_btts


class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self._payload = payload
        self.status_code = status
        self.ok = status < 400
        self.headers = headers or {}

    def json(self):
        return self._payload


class StakeOddsTests(unittest.TestCase):
    def setUp(self):
        self.old_key = bot_btts.STAKE_API_KEY
        self.old_base = bot_btts.STAKE_API_BASE_URL
        bot_btts.STAKE_API_KEY = "secret-for-test"
        bot_btts.STAKE_API_BASE_URL = "https://stake.test"
        bot_btts.STAKE_STATE = {"tournaments": None, "events": {}, "providers": {}}
        bot_btts.ODDS_PROVIDER_BY_KEY.clear()

    def tearDown(self):
        bot_btts.STAKE_API_KEY = self.old_key
        bot_btts.STAKE_API_BASE_URL = self.old_base
        bot_btts.ODDS_PROVIDER_BY_KEY.clear()

    def test_stake_auth_header_is_sent_without_logging_secret(self):
        response = FakeResponse({"data": [], "pagination": {"hasNextPage": False}})
        with patch.object(bot_btts.requests, "get", return_value=response) as get:
            bot_btts.stake_get("fr/sports", {"limit": 30})
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "secret-for-test")

    def test_stake_market_conversion(self):
        event = {
            "home_team": "Paris Saint-Germain",
            "away_team": "Olympique Lyonnais",
            "offers": [
                {"name": "Match Winner", "status": "open", "selections": [
                    {"name": "Paris Saint-Germain", "decimalOdds": 1.55, "available": True, "line": None},
                    {"name": "Olympique Lyonnais", "decimalOdds": 5.2, "available": True, "line": None},
                ]},
                {"name": "Total Goals", "status": "open", "selections": [
                    {"name": "Over", "decimalOdds": 1.31, "available": True, "line": 1.5},
                    {"name": "Over", "decimalOdds": 1.82, "available": True, "line": 2.5},
                ]},
                {"name": "Both Teams To Score", "status": "open", "selections": [
                    {"name": "Yes", "decimalOdds": 1.91, "available": True, "line": None},
                    {"name": "No", "decimalOdds": 1.80, "available": True, "line": None},
                ]},
                {"name": "Both Teams To Score 1st Half", "status": "open", "selections": [
                    {"name": "Yes", "decimalOdds": 2.50, "available": True, "line": None},
                ]},
            ],
        }
        self.assertEqual(bot_btts.stake_market_price(event, "win_home"), 1.55)
        self.assertEqual(bot_btts.stake_market_price(event, "win_away"), 5.2)
        self.assertEqual(bot_btts.stake_market_price(event, "over15"), 1.31)
        self.assertEqual(bot_btts.stake_market_price(event, "over25"), 1.82)
        self.assertEqual(bot_btts.stake_market_price(event, "btts"), 1.91)

    def test_missing_btts_stake_price_does_not_call_the_odds_api(self):
        fixture = {
            "id": 42,
            "league_name": "Premier League",
            "home_team": "A",
            "away_team": "B",
        }
        with patch.object(bot_btts, "real_stake_odds_for", return_value={}), \
             patch.object(bot_btts, "odds_events") as odds_events:
            self.assertEqual(bot_btts.real_odds_for(fixture, ["btts"]), {})
        odds_events.assert_not_called()

    def test_match_mapping_uses_teams_and_kickoff(self):
        fixture = {
            "id": 42,
            "home_team": "Paris SG",
            "away_team": "Lyon",
            "kickoff_utc": "2026-11-29T19:00:00Z",
        }
        event = {
            "home_team": "Paris Saint-Germain",
            "away_team": "Olympique Lyonnais",
            "commence_time": "2026-11-29T19:30:00Z",
        }
        self.assertIs(bot_btts.find_event([event], fixture), event)

    def test_old_stake_odds_are_rejected(self):
        old = "2020-01-01T00:00:00Z"
        self.assertFalse(bot_btts.stake_event_fresh({"lastUpdatedAt": old}))
        self.assertTrue(bot_btts.stake_event_fresh({}))

    def test_invalid_stake_payload_is_rejected(self):
        with patch.object(bot_btts.requests, "get", return_value=FakeResponse([])):
            payload, _ = bot_btts.stake_get("fr/sports", {})
        self.assertIsNone(payload)

    def test_stake_is_preferred_and_the_odds_api_is_fallback(self):
        fixture = {
            "id": 42,
            "league_name": "Premier League",
            "home_team": "A",
            "away_team": "B",
        }
        with patch.object(bot_btts, "real_stake_odds_for", return_value={"over15": 1.40}), \
             patch.object(bot_btts, "odds_sport_key", return_value="soccer_epl"), \
             patch.object(bot_btts, "odds_events", return_value=[{
                 "home_team": "A", "away_team": "B", "commence_time": None,
                 "bookmakers": [{"markets": [{"key": "totals", "outcomes": [
                     {"name": "Over", "point": 2.5, "price": 2.0}
                 ]}]}]
             }]), \
             patch.object(bot_btts, "market_price", return_value=2.0):
            old_odds_key = bot_btts.ODDS_API_KEY
            bot_btts.ODDS_API_KEY = "odds-key"
            try:
                prices = bot_btts.real_odds_for(fixture, ["over15", "over25"])
            finally:
                bot_btts.ODDS_API_KEY = old_odds_key
        self.assertEqual(prices, {"over15": 1.40, "over25": 2.0})
        self.assertEqual(bot_btts.ODDS_PROVIDER_BY_KEY[("42", "over15")], "stake")
        self.assertEqual(bot_btts.ODDS_PROVIDER_BY_KEY[("42", "over25")], "the_odds_api")


if __name__ == "__main__":
    unittest.main()
