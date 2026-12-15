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


if __name__ == "__main__":
    unittest.main()
