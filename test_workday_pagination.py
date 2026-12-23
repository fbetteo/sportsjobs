import os
import unittest

# utils builds an Airtable table handle at import time; tests never call Airtable.
os.environ.setdefault("AIRTABLE_TOKEN", "test")
os.environ.setdefault("AIRTABLE_BASE", "appTest")
os.environ.setdefault("AIRTABLE_JOBS_TABLE", "jobs")

from workday_scraper import WorkdayCompanyScraper  # noqa: E402


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class FirstPageTotalSession:
    """Serves 45 postings 20 at a time, reporting the total only on the first page, as PUMA does."""

    def __init__(self, total_postings=45):
        self.titles = [f"Data Analyst {n}" for n in range(total_postings)]

    def post(self, _url, json, timeout):
        offset, limit = json["offset"], json["limit"]
        page = self.titles[offset : offset + limit]
        return FakeResponse(
            {
                "total": len(self.titles) if offset == 0 else 0,
                "jobPostings": [
                    {"title": title, "externalPath": f"/job/London/{title.replace(' ', '-')}_R{n}"}
                    for n, title in enumerate(page, start=offset)
                ],
            }
        )


class WorkdayPaginationTests(unittest.TestCase):
    def test_reads_every_page_when_later_pages_report_zero_total(self):
        scraper = WorkdayCompanyScraper(
            "PUMA",
            {"host": "puma.wd502.myworkdayjobs.com", "tenant": "puma", "site": "Jobs_at_Puma", "logo": []},
            existing_urls=[],
            session=FirstPageTotalSession(),
        )

        jobs = scraper.get_jobs_available()

        self.assertEqual(len(jobs), 45)
        self.assertEqual(jobs[-1]["title"], "Data Analyst 44")


class JobDetailSession:
    def __init__(self, country, code):
        self.country = {"descriptor": country}
        self.code = {"alpha2Code": code}

    def get(self, _url, timeout):
        return FakeResponse(
            {
                "jobPostingInfo": {
                    "posted": True,
                    "canApply": True,
                    "location": "Head Office",
                    "country": self.country,
                    "jobRequisitionLocation": {"country": self.code},
                }
            }
        )


class WorkdayCountryTests(unittest.TestCase):
    def scraped_country(self, country, code):
        scraper = WorkdayCompanyScraper(
            "Topgolf",
            {"host": "x.wd1.myworkdayjobs.com", "tenant": "x", "site": "Careers", "logo": []},
            existing_urls=[],
            session=JobDetailSession(country, code),
        )
        job = {
            "title": "Data Engineer",
            "url": "https://x.wd1.myworkdayjobs.com/Careers/job/Dallas/Data-Engineer_R1",
            "external_path": "/job/Dallas/Data-Engineer_R1",
        }
        other_data = scraper._scrape_job(job)["other_data"]
        return other_data["country"], other_data["country_code"]

    def test_us_jobs_use_the_country_name_the_site_filters_on(self):
        self.assertEqual(
            self.scraped_country("United States of America", "US"), ("united states", "US")
        )

    def test_other_countries_keep_their_workday_name(self):
        self.assertEqual(self.scraped_country("Germany", "DE"), ("germany", "DE"))


if __name__ == "__main__":
    unittest.main()
