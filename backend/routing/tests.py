from django.test import SimpleTestCase
from unittest.mock import patch

from .geocode import suggest_places
from .recommend import recommend_route
from .risk import apply_load_rules, classify_rain, classify_snow, classify_wind, evaluate_checkpoint_weather


class RiskRulesTests(SimpleTestCase):
    def test_wind_buckets(self):
        self.assertEqual(classify_wind(10), "low")
        self.assertEqual(classify_wind(25), "moderate")
        self.assertEqual(classify_wind(35), "high")
        self.assertEqual(classify_wind(45), "severe")
        self.assertEqual(classify_wind(55), "no_travel")

    def test_rain_snow_buckets(self):
        self.assertEqual(classify_rain(0.05), "low")
        self.assertEqual(classify_rain(0.10), "moderate")
        self.assertEqual(classify_rain(0.25), "high")
        self.assertEqual(classify_rain(0.50), "severe")
        self.assertEqual(classify_rain(1.01), "no_travel")
        self.assertEqual(classify_snow(0.4), "low")
        self.assertEqual(classify_snow(0.5), "moderate")
        self.assertEqual(classify_snow(3.1), "no_travel")

    def test_load_rules(self):
        self.assertEqual(apply_load_rules(55, 1000, "no_travel"), "no_travel")
        self.assertEqual(apply_load_rules(50, 31000, "severe"), "no_travel")
        self.assertEqual(apply_load_rules(50, 20000, "severe"), "severe")
        self.assertEqual(apply_load_rules(40, 41000, "high"), "severe")
        self.assertEqual(apply_load_rules(40, 30000, "high"), "high")

    def test_overall_worst(self):
        result = evaluate_checkpoint_weather(
            {"wind_mph": 20, "rain_in_hr": 0.6, "snow_in_hr": 0},
            load_lb=20000,
        )
        self.assertEqual(result["overall_risk"], "severe")


class RecommendTests(SimpleTestCase):
    def test_prefers_fewer_severe_miles(self):
        routes = [
            {
                "id": "a",
                "miles_by_risk": {"no_travel": 0, "severe": 40, "high": 0},
                "average_risk_score": 2.0,
                "duration_s": 1000,
            },
            {
                "id": "b",
                "miles_by_risk": {"no_travel": 0, "severe": 10, "high": 50},
                "average_risk_score": 3.0,
                "duration_s": 2000,
            },
        ]
        self.assertEqual(recommend_route(routes), "b")


class SuggestTests(SimpleTestCase):
    @patch("routing.geocode.requests.get")
    def test_suggest_keeps_us_and_india(self, mock_get):
        mock_get.return_value.status_code = 200
        mock_get.return_value.raise_for_status = lambda: None
        mock_get.return_value.json.return_value = {
            "results": [
                {
                    "name": "Chicago",
                    "admin1": "Illinois",
                    "country": "United States",
                    "country_code": "US",
                    "latitude": 41.85,
                    "longitude": -87.65,
                },
                {
                    "name": "Mumbai",
                    "admin1": "Maharashtra",
                    "country": "India",
                    "country_code": "IN",
                    "latitude": 19.08,
                    "longitude": 72.88,
                },
                {
                    "name": "Toronto",
                    "admin1": "Ontario",
                    "country": "Canada",
                    "country_code": "CA",
                    "latitude": 43.65,
                    "longitude": -79.38,
                },
            ]
        }
        hits = suggest_places("mu", limit=6)
        codes = {h["label"] for h in hits}
        self.assertTrue(any("Chicago" in c for c in codes))
        self.assertTrue(any("Mumbai" in c for c in codes))
        self.assertFalse(any("Toronto" in c for c in codes))
