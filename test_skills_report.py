import unittest

import pandas as pd

from skills_report import period_label, segment_of, skills_in


def found(description):
    return {skill for skill, present in skills_in(description).items() if present}


class SkillsInTest(unittest.TestCase):
    def test_finds_skills_in_requirements(self):
        text = "Experience with SQL, R, or Python. Build ML models and Tableau dashboards. Use AI coding agents."
        self.assertEqual(found(text), {"SQL", "R", "Python", "Machine learning", "Tableau / Power BI", "AI"})

    def test_ignores_ai_in_the_hiring_process(self):
        text = (
            "Every application is reviewed by a member of our team (AI is not used in our recruitment process). "
            "Our guidelines cover our approach to the use of AI during the interview."
        )
        self.assertNotIn("AI", found(text))

    def test_keeps_other_skills_in_hiring_sentences(self):
        self.assertIn("Python", found("Applicants should know Python."))

    def test_r_and_d_is_not_the_r_language(self):
        for text in ["Basketball Operations R \\&D.", "Our R&D group", "R/GA agency", "the Ravens' R's"]:
            with self.subTest(text=text):
                self.assertNotIn("R", found(text))

    def test_skill_words_inside_other_words_do_not_count(self):
        self.assertEqual(found("Said she was fair, HTML and email"), set())


class SegmentTest(unittest.TestCase):
    def test_segments_by_sport(self):
        self.assertEqual(segment_of("Football - Soccer"), "Soccer")
        self.assertEqual(segment_of("Football - NFL"), "US major leagues")
        self.assertIsNone(segment_of("Golf"))
        self.assertIsNone(segment_of(None))


class PeriodLabelTest(unittest.TestCase):
    def test_cuts_the_current_half_year_at_the_window_end(self):
        end = pd.Timestamp("2026-11-01", tz="UTC")
        self.assertEqual(period_label(pd.Timestamp("2025-07-01", tz="UTC"), end), "Jul–Dec 2025")
        self.assertEqual(period_label(pd.Timestamp("2026-07-01", tz="UTC"), end), "Jul–Oct 2026")


if __name__ == "__main__":
    unittest.main()
