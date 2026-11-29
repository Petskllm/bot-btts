import json
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch
import bot_btts

class MontanteTests(unittest.TestCase):
    def fixture_result(self, fid, market="home", prob=0.75):
        fixture = {"id": fid, "home_team": f"Home {fid}", "away_team": f"Away {fid}",
                   "league_name": "Premier League", "league_id": 1,
                   "kickoff_utc": "2026-11-29T18:00:00Z"}
        candidate = {"market": market, "prob": prob, "score": prob}
        form = {"n": 5, "o15": .8, "scored": .8, "conceded": .8}
        return {"fixture": fixture, "candidates": [candidate], "home_form": form, "away_form": form}

    def test_builder_limits_paliers_and_excludes_forbidden_markets(self):
        results = [self.fixture_result(i, "btts" if i == 1 else "home", .75) for i in range(1, 12)]
        with patch.object(bot_btts, "ticket_window_ok", return_value=True), patch.object(bot_btts, "ticket_league_ok", return_value=True):
            paliers = bot_btts.build_montante(results, datetime(2026, 11, 29, 12, tzinfo=bot_btts.PARIS))
        self.assertLessEqual(len(paliers), 7)
        self.assertTrue(all(2 <= len(p["legs"]) <= 3 for p in paliers))
        self.assertTrue(all(leg["market"] not in {"btts", "over25"} for p in paliers for leg in p["legs"]))
        self.assertTrue(all(1.70 <= p["total_odds"] <= 2.20 for p in paliers))

    def test_due_uses_real_previous_send_time(self):
        now = datetime(2026, 11, 29, 14, tzinfo=bot_btts.PARIS)
        data = {"last_sent_at": "2026-11-29T12:30:00+01:00"}
        self.assertFalse(bot_btts.montante_due(data, now))
        self.assertTrue(bot_btts.montante_due(data, datetime(2026, 11, 29, 14, 31, tzinfo=bot_btts.PARIS)))

    def test_persistence_is_daily(self):
        with tempfile.TemporaryDirectory() as d, patch.object(bot_btts, "MONTANTE_FILE", d + "/montante.json"):
            bot_btts.write_json(bot_btts.MONTANTE_FILE, {"date": "2026-11-29", "paliers": []})
            self.assertIsNotNone(bot_btts.load_montante(datetime(2026, 11, 29, tzinfo=bot_btts.PARIS).date()))
            self.assertIsNone(bot_btts.load_montante(datetime(2026, 11, 30, tzinfo=bot_btts.PARIS).date()))

if __name__ == "__main__":
    unittest.main()
