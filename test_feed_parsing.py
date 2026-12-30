import json
import unittest

from feed_parsing import (
    parse_bamboohr_detail,
    parse_bamboohr_list,
    parse_jazzhr_job_links,
    parse_jobposting_jsonld,
    parse_pinpoint_postings,
    parse_recruitee_offers,
    parse_successfactors_rss,
    parse_teamtailor_rss,
)


class RecruiteeTests(unittest.TestCase):
    def test_parses_published_offers_and_skips_drafts(self):
        text = json.dumps(
            {
                "offers": [
                    {
                        "title": " Data Analyst - VIP ",
                        "careers_url": "https://hardrockdigital.recruitee.com/o/data-analyst-vip",
                        "status": "published",
                        "description": "<p>Model player value.</p>",
                        "requirements": "<ul><li>SQL</li></ul>",
                        "locations": [
                            {"city": "Hollywood", "state": "Florida", "country": "United States"},
                            {"city": "Hollywood", "state": "Florida", "country": "United States"},
                        ],
                        "remote": False,
                        "hybrid": True,
                        "employment_type_code": "parttime_permanent",
                        "country": "United States",
                        "country_code": "US",
                    },
                    {"title": "Draft", "careers_url": "x", "status": "draft"},
                ]
            }
        )
        self.assertEqual(
            parse_recruitee_offers(text),
            [
                {
                    "title": "Data Analyst - VIP",
                    "url": "https://hardrockdigital.recruitee.com/o/data-analyst-vip",
                    "description_html": "<p>Model player value.</p><h2>Requirements</h2><ul><li>SQL</li></ul>",
                    "location": "Hollywood, Florida, United States",
                    "hours": "Part-time",
                    "work_mode": "Hybrid",
                    "country": "United States",
                    "country_code": "US",
                }
            ],
        )


class TeamtailorTests(unittest.TestCase):
    def test_parses_rss_items_with_locations(self):
        text = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:tt="https://teamtailor.com/locations">
  <channel>
    <item>
      <title>Data Collection Analyst (Performance Data)</title>
      <description>&lt;p&gt;Collect &amp;amp; QA Opta data.&lt;/p&gt;</description>
      <link>https://statsperform.teamtailor.com/jobs/1-data-collection-analyst</link>
      <remoteStatus>hybrid</remoteStatus>
      <tt:locations>
        <tt:location><tt:city>London</tt:city><tt:country>United Kingdom</tt:country></tt:location>
        <tt:location><tt:city>Leeds</tt:city><tt:country>United Kingdom</tt:country></tt:location>
      </tt:locations>
    </item>
  </channel>
</rss>"""
        self.assertEqual(
            parse_teamtailor_rss(text),
            [
                {
                    "title": "Data Collection Analyst (Performance Data)",
                    "url": "https://statsperform.teamtailor.com/jobs/1-data-collection-analyst",
                    "description_html": "<p>Collect &amp; QA Opta data.</p>",
                    "location": "London, United Kingdom; Leeds, United Kingdom",
                    "hours": "Full-time",
                    "work_mode": "Hybrid",
                    "country": None,
                    "country_code": None,
                }
            ],
        )


class PinpointTests(unittest.TestCase):
    def test_joins_description_sections_and_location(self):
        text = json.dumps(
            {
                "data": [
                    {
                        "title": "Senior Data Scientist",
                        "url": "https://careers.dazn.com/en/postings/abc",
                        "description": "<p>Personalisation models.</p>",
                        "key_responsibilities_header": "You will:",
                        "key_responsibilities": "<ul><li>Ship models</li></ul>",
                        "skills_knowledge_expertise_header": "You have:",
                        "skills_knowledge_expertise": "",
                        "benefits": None,
                        "location": {"city": "London", "province": "", "name": "UK - London"},
                        "workplace_type": "onsite",
                        "employment_type": "permanent_full_time",
                    }
                ]
            }
        )
        self.assertEqual(
            parse_pinpoint_postings(text),
            [
                {
                    "title": "Senior Data Scientist",
                    "url": "https://careers.dazn.com/en/postings/abc",
                    "description_html": "<p>Personalisation models.</p><h2>You will:</h2><ul><li>Ship models</li></ul>",
                    "location": "London",
                    "hours": "Full-time",
                    "work_mode": None,
                    "country": None,
                    "country_code": None,
                }
            ],
        )


class SuccessFactorsTests(unittest.TestCase):
    def test_splits_location_from_title_and_drops_tracking_query(self):
        text = """<rss version="2.0"><channel>
<item>
  <title>Community Outreach Coach (Powerchair) (Manchester, GB)</title>
  <description>&lt;p&gt;Coach.&lt;/p&gt;</description>
  <link>https://careers.cityfootballgroup.com/job/Manchester-Coach/1461748833/?feedId=null&amp;utm_source=J2WRSS</link>
</item>
<item>
  <title>Senior Data Scientist</title>
  <link>https://careers.cityfootballgroup.com/job/Manchester-Senior-Data-Scientist/1464234933/</link>
</item>
</channel></rss>"""
        self.assertEqual(
            parse_successfactors_rss(text),
            [
                {
                    "title": "Community Outreach Coach (Powerchair)",
                    "url": "https://careers.cityfootballgroup.com/job/Manchester-Coach/1461748833/",
                    "description_html": "<p>Coach.</p>",
                    "location": "Manchester, GB",
                    "hours": "Full-time",
                    "work_mode": None,
                    "country": None,
                    "country_code": None,
                },
                {
                    "title": "Senior Data Scientist",
                    "url": "https://careers.cityfootballgroup.com/job/Manchester-Senior-Data-Scientist/1464234933/",
                    "description_html": "",
                    "location": "",
                    "hours": "Full-time",
                    "work_mode": None,
                    "country": None,
                    "country_code": None,
                },
            ],
        )


class JazzHRTests(unittest.TestCase):
    def test_list_page_links_are_unique_and_titled_from_slug(self):
        url = "https://smartodds.applytojob.com/apply/OZE9mgQ81k/Quantitative-Analyst-Football"
        text = f'<a href="{url}">Quantitative Analyst</a> <a href="{url}">Apply</a>'
        self.assertEqual(
            parse_jazzhr_job_links(text),
            [{"title": "Quantitative Analyst Football", "url": url}],
        )

    def test_reads_jobposting_jsonld_and_ignores_other_blocks(self):
        url = "https://smartodds.applytojob.com/apply/OZE9mgQ81k/Quantitative-Analyst-Football"
        text = """
<script type="application/ld+json">{"@type": "Organization", "name": "Smartodds"}</script>
<script type="application/ld+json">{"@type": "JobPosting",
  "title": "Quantitative Analyst &ndash; Football",
  "description": "<p>Build football models.</p>",
  "employmentType": "FULL_TIME",
  "jobLocation": {"@type": "Place", "address": {"addressLocality": "London", "addressRegion": "London"}}}
</script>"""
        self.assertEqual(
            parse_jobposting_jsonld(text, url),
            {
                "title": "Quantitative Analyst \u2013 Football",
                "url": url,
                "description_html": "<p>Build football models.</p>",
                "location": "London",
                "hours": "Full-time",
                "work_mode": None,
                "country": None,
                "country_code": None,
            },
        )
        self.assertIsNone(parse_jobposting_jsonld("<html></html>", url))


class BambooHRTests(unittest.TestCase):
    def test_list_builds_job_urls_from_board_host(self):
        text = json.dumps({"result": [{"id": "222", "jobOpeningName": " Data Engineer "}]})
        self.assertEqual(
            parse_bamboohr_list(text, "https://sportlogiq.bamboohr.com/careers/list"),
            [{"title": "Data Engineer", "url": "https://sportlogiq.bamboohr.com/careers/222"}],
        )

    def test_detail_reads_description_location_and_hours(self):
        text = json.dumps(
            {
                "result": {
                    "jobOpening": {
                        "jobOpeningName": "Data Engineer",
                        "description": "<p>Hockey tracking data.</p>",
                        "employmentStatusLabel": "Part-Time, Contract",
                        "location": {
                            "city": "MONTREAL",
                            "state": "Quebec",
                            "addressCountry": "Canada",
                        },
                    }
                }
            }
        )
        url = "https://sportlogiq.bamboohr.com/careers/222"
        self.assertEqual(
            parse_bamboohr_detail(text, url),
            {
                "title": "Data Engineer",
                "url": url,
                "description_html": "<p>Hockey tracking data.</p>",
                "location": "Montreal, Quebec, Canada",
                "hours": "Part-time",
                "work_mode": None,
                "country": None,
                "country_code": None,
            },
        )

    def test_remote_job_uses_the_country_from_ats_location(self):
        # Regression: Canada Soccer's remote jobs had no location and were filed under the US.
        opening = {
            "jobOpeningName": "Data & Analytics Lead",
            "location": {"city": None, "state": None, "addressCountry": None},
            "atsLocation": {"country": "Canada", "state": None, "city": None},
        }
        posting = parse_bamboohr_detail(
            json.dumps({"result": {"jobOpening": opening}}),
            "https://canadasoccer.bamboohr.com/careers/64",
        )
        self.assertEqual(posting["location"], "Canada")


if __name__ == "__main__":
    unittest.main()
