import os
import unittest

# utils builds an Airtable table handle at import time; tests never call Airtable.
os.environ.setdefault("AIRTABLE_TOKEN", "test")
os.environ.setdefault("AIRTABLE_BASE", "appTest")
os.environ.setdefault("AIRTABLE_JOBS_TABLE", "jobs")

import utils  # noqa: E402


class FootballSportTests(unittest.TestCase):
    def test_plain_football_is_soccer(self):
        # Regression: Smartodds and City Football Group jobs were tagged NFL.
        self.assertEqual(
            utils.add_sport_list(
                "Quantitative Analyst - Football",
                "Build models for club football across Europe.",
            ),
            ["Football - Soccer"],
        )

    def test_soccer_league_names_are_soccer(self):
        self.assertEqual(
            utils.add_sport_list("Data Scientist", "Join Manchester City in the Premier League."),
            ["Football - Soccer"],
        )

    def test_nfl_signals_win_over_plain_football(self):
        self.assertEqual(
            utils.add_sport_list(
                "Football Analyst",
                "The Detroit Lions are a member club of the NFL.",
            ),
            ["Football - NFL"],
        )
        self.assertEqual(
            utils.add_sport_list("Data Analyst", "Support our college football program."),
            ["Football - NFL"],
        )

    def test_no_sport_mentioned(self):
        self.assertEqual(utils.add_sport_list("Data Analyst", "Payments reporting."), [])


if __name__ == "__main__":
    unittest.main()
