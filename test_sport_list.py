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

    def test_sport_in_title_wins_over_other_leagues_in_description(self):
        self.assertEqual(
            utils.add_sport_list(
                "NHL Trading Analyst", "Knowledge of NFL, NBA, MLB, NHL, soccer, and tennis."
            ),
            ["Hockey"],
        )

    def test_list_of_sports_the_company_serves_gives_no_tag(self):
        self.assertEqual(
            utils.add_sport_list(
                "DevOps Engineer", "Work with the leaders of golf, baseball, and football."
            ),
            [],
        )

    def test_multi_team_owner_gives_no_tag(self):
        self.assertEqual(
            utils.add_sport_list(
                "Analytics Intern",
                "We own the Maple Leafs (NHL), Raptors (NBA), Toronto FC (MLS) and TFC II (MLS NEXT).",
            ),
            [],
        )

    def test_most_mentioned_sport_wins_over_company_boilerplate(self):
        self.assertEqual(
            utils.add_sport_list(
                "Camera Engineer",
                "Our golf broadcast products redefine how golf is played. Join our golf range team "
                "and build golf simulators, "
                "and work with the leaders of golf, baseball, and football.",
            ),
            ["Golf"],
        )

    def test_formula_1_spellings(self):
        for name in ("Formula 1", "Formula One", "Formula1"):
            self.assertEqual(
                utils.add_sport_list("Aero Engineer", f"Join our {name} team."), ["Formula 1"]
            )

    def test_no_sport_mentioned(self):
        self.assertEqual(utils.add_sport_list("Data Analyst", "Payments reporting."), [])


if __name__ == "__main__":
    unittest.main()
