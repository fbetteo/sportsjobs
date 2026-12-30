"""Scrape companies whose ATS publishes a public job feed.

To add a company, give its ATS and the feed URL:
- Recruitee: https://<slug>.recruitee.com/api/offers/
- Teamtailor: https://<careers host>/jobs.rss
- Pinpoint: https://<slug>.pinpointhq.com/postings.json
- SuccessFactors: https://<careers host>/services/rss/job/?locale=en_GB
- JazzHR: https://<slug>.applytojob.com/apply (list page; details come from each job page)
- BambooHR: https://<slug>.bamboohr.com/careers/list (details come from <job url>/detail)
"""

from urllib.parse import urlsplit

import markdownify
import requests

import base_scraper.companyscraper
from base_scraper.companyscraper import BROWSER_USER_AGENT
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
from hetzner_utils import get_urls_by_domain, start_postgres_connection
from job_titles import title_matches_keywords

PARSERS = {
    "recruitee": parse_recruitee_offers,
    "teamtailor": parse_teamtailor_rss,
    "pinpoint": parse_pinpoint_postings,
    "successfactors": parse_successfactors_rss,
    "jazzhr": parse_jazzhr_job_links,
}


def favicon_logo(domain, filename):
    return [
        {
            "url": f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
            "filename": filename,
        }
    ]


COMPANIES = {
    "Hard Rock Digital": {
        "ats": "recruitee",
        "feed_url": "https://hardrockdigital.recruitee.com/api/offers/",
        "logo": favicon_logo("hardrock.bet", "hard_rock_digital.png"),
    },
    "Better Collective": {
        "ats": "recruitee",
        "feed_url": "https://bettercollective.recruitee.com/api/offers/",
        "logo": [
            {
                "url": "https://careers.recruiteecdn.com/image/upload/q_auto,w_1920,c_limit/production/images/BfCE/9eGJggXxZRS9.png",
                "filename": "better_collective.png",
            }
        ],
    },
    "GRID": {
        "ats": "recruitee",
        "feed_url": "https://grid.recruitee.com/api/offers/",
        "logo": [
            {
                "url": "https://careers.recruiteecdn.com/image/upload/q_auto,w_1920,c_limit/production/images/BmTp/bYXGUfWFPFuJ.png",
                "filename": "grid.png",
            }
        ],
    },
    "Stats Perform": {
        "ats": "teamtailor",
        "feed_url": "https://statsperform.teamtailor.com/jobs.rss",
        "logo": favicon_logo("statsperform.com", "stats_perform.png"),
    },
    "Formula E": {
        "ats": "teamtailor",
        "feed_url": "https://careers.fiaformulae.com/jobs.rss",
        "logo": favicon_logo("fiaformulae.com", "formula_e.png"),
    },
    "Spiideo": {
        "ats": "teamtailor",
        "feed_url": "https://spiideo.teamtailor.com/jobs.rss",
        "logo": favicon_logo("spiideo.com", "spiideo.png"),
    },
    "DAZN": {
        "ats": "pinpoint",
        "feed_url": "https://dazn.pinpointhq.com/postings.json",
        "logo": favicon_logo("dazn.com", "dazn.png"),
    },
    "Manchester United": {
        "ats": "pinpoint",
        "feed_url": "https://manutd-careers.pinpointhq.com/postings.json",
        "logo": favicon_logo("manutd.com", "manchester_united.png"),
    },
    "Aston Martin F1 Team": {
        "ats": "pinpoint",
        "feed_url": "https://astonmartinf1.pinpointhq.com/postings.json",
        "logo": favicon_logo("astonmartinf1.com", "aston_martin_f1.png"),
    },
    "ProphetX": {
        "ats": "pinpoint",
        "feed_url": "https://prophetexchange.pinpointhq.com/postings.json",
        "logo": favicon_logo("prophetx.co", "prophetx.png"),
    },
    "City Football Group": {
        "ats": "successfactors",
        "feed_url": "https://careers.cityfootballgroup.com/services/rss/job/?locale=en_GB",
        "logo": favicon_logo("cityfootballgroup.com", "city_football_group.png"),
    },
    "Smartodds": {
        "ats": "jazzhr",
        "feed_url": "https://smartodds.applytojob.com/apply",
        "logo": favicon_logo("smartodds.co.uk", "smartodds.png"),
    },
    "Sportlogiq": {
        "ats": "bamboohr",
        "feed_url": "https://sportlogiq.bamboohr.com/careers/list",
        "logo": favicon_logo("sportlogiq.com", "sportlogiq.png"),
    },
    "Opendorse": {
        "ats": "bamboohr",
        "feed_url": "https://opendorse.bamboohr.com/careers/list",
        "logo": favicon_logo("opendorse.com", "opendorse.png"),
    },
    "SailGP": {
        "ats": "bamboohr",
        "feed_url": "https://sailgp.bamboohr.com/careers/list",
        "logo": favicon_logo("sailgp.com", "sailgp.png"),
    },
    "Sportable": {
        "ats": "bamboohr",
        "feed_url": "https://sportable.bamboohr.com/careers/list",
        "logo": favicon_logo("sportable.com", "sportable.png"),
    },
    "World Anti-Doping Agency": {
        "ats": "bamboohr",
        "feed_url": "https://wada.bamboohr.com/careers/list",
        "logo": favicon_logo("wada-ama.org", "wada.png"),
    },
    "Trackman": {
        "ats": "recruitee",
        "feed_url": "https://trackman.recruitee.com/api/offers/",
        "logo": favicon_logo("trackman.com", "trackman.png"),
    },
    "Swish Analytics": {
        "ats": "teamtailor",
        "feed_url": "https://swishanalytics.na.teamtailor.com/jobs.rss",
        "logo": favicon_logo("swishanalytics.com", "swish_analytics.png"),
    },
    "Dabble": {
        "ats": "teamtailor",
        "feed_url": "https://dabble.teamtailor.com/jobs.rss",
        "logo": favicon_logo("dabble.com", "dabble.png"),
    },
    "FIFA": {
        "ats": "pinpoint",
        "feed_url": "https://fifa-careers.pinpointhq.com/postings.json",
        "logo": favicon_logo("fifa.com", "fifa.png"),
    },
    "Canada Soccer": {
        "ats": "bamboohr",
        "feed_url": "https://canadasoccer.bamboohr.com/careers/list",
        "logo": favicon_logo("canadasoccer.com", "canada_soccer.png"),
    },
    "BetWarrior": {
        "ats": "bamboohr",
        "feed_url": "https://betwarrior.bamboohr.com/careers/list",
        "logo": favicon_logo("betwarrior.com", "betwarrior.png"),
    },
    "EveryMatrix": {
        "ats": "teamtailor",
        "feed_url": "https://everymatrix.teamtailor.com/jobs.rss",
        "logo": favicon_logo("everymatrix.com", "everymatrix.png"),
    },
    # The feed only lists the newest 20 of HKJC's ~300 openings; daily runs still catch new ones.
    "Hong Kong Jockey Club": {
        "ats": "successfactors",
        "feed_url": "https://careers.hkjc.com/services/rss/job/?locale=en_US",
        "logo": favicon_logo("hkjc.com", "hong_kong_jockey_club.png"),
    },
}


def get_existing_urls(urls):
    """Every stored URL on the postings' domains, so long-open jobs are not re-added."""
    domains = {urlsplit(url).netloc for url in urls}
    if not domains:
        return []
    conn = start_postgres_connection()
    try:
        with conn as conn:
            return [url for domain in domains for url in get_urls_by_domain(conn, domain)]
    finally:
        if conn and conn.closed == 0:
            conn.close()


class FeedCompanyScraper(base_scraper.companyscraper.CompanyScraper):
    REQUEST_TIMEOUT = 30

    def __init__(self, company, attributes):
        super().__init__(driver=None, existing_urls=[])
        self.company = company
        self.logo = attributes["logo"]
        self.feed_url = attributes["feed_url"]
        self.ats = attributes["ats"]

    def open_site(self):
        return None

    def fetch(self, url):
        response = requests.get(
            url,
            headers={"User-Agent": BROWSER_USER_AGENT},
            timeout=self.REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        return response.text

    def parse_feed(self, text):
        return PARSERS[self.ats](text)

    def get_jobs_available(self):
        postings = self.parse_feed(self.fetch(self.feed_url))
        self.recent_urls = get_existing_urls(posting["url"] for posting in postings)
        jobs = [
            posting
            for posting in postings
            if title_matches_keywords(posting["title"], self.keywords)
            and posting["url"] not in self.recent_urls
        ]
        print(
            f"Found {len(jobs)} new matching jobs for {self.company} "
            f"({len(postings)} listings checked)"
        )
        return jobs

    def _scrape_job(self, job):
        location_value = job["location"]
        other_data = {"company": self.company}
        if job["country"] and job["country_code"]:
            other_data["country"] = job["country"].lower()
            other_data["country_code"] = job["country_code"].upper()
        if job["work_mode"]:
            location_value = f"{location_value}, {job['work_mode']}".strip(", ")
            other_data["remote"] = "Yes"
            other_data["remote_office"] = "Remote" if job["location"] else "Global Remote"
        return {
            "job": job,
            "location_value": location_value,
            "hours": job["hours"],
            "full_description": markdownify.markdownify(
                job["description_html"], heading_style="ATX"
            ),
            "other_data": other_data,
        }


class JazzHRCompanyScraper(FeedCompanyScraper):
    """The JazzHR list page has only links; each job page holds a JobPosting JSON-LD."""

    def _scrape_job(self, job):
        try:
            posting = parse_jobposting_jsonld(self.fetch(job["url"]), job["url"])
        except requests.RequestException as error:
            print(f"Error fetching JazzHR job {job['url']}: {error}")
            return None
        if posting is None:
            print(f"No JobPosting data on {job['url']}, skipping")
            return None
        return super()._scrape_job(posting)


class BambooHRCompanyScraper(FeedCompanyScraper):
    """BambooHR lists jobs as JSON without descriptions; each job has a JSON detail."""

    def parse_feed(self, text):
        return parse_bamboohr_list(text, self.feed_url)

    def _scrape_job(self, job):
        try:
            posting = parse_bamboohr_detail(self.fetch(f"{job['url']}/detail"), job["url"])
        except (requests.RequestException, KeyError, ValueError) as error:
            print(f"Error fetching BambooHR job {job['url']}: {error}")
            return None
        return super()._scrape_job(posting)


SCRAPER_CLASSES = {"jazzhr": JazzHRCompanyScraper, "bamboohr": BambooHRCompanyScraper}


def main():
    for company, attributes in COMPANIES.items():
        print(f"Running {attributes['ats']} feed scraper for {company}")
        scraper_class = SCRAPER_CLASSES.get(attributes["ats"], FeedCompanyScraper)
        scraper_class(company, attributes).main()


if __name__ == "__main__":
    main()
