"""List the ATS job boards that no longer answer, so dead sources get noticed.

Read-only: it does not touch the database. Exits 1 when a board is broken.
Run it any time with: python check_boards.py
"""

import ast
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from adp_parsing import ADP_DOMAIN
from feed_parsing import (
    parse_jazzhr_job_links,
    parse_pinpoint_postings,
    parse_recruitee_offers,
    parse_successfactors_rss,
    parse_teamtailor_rss,
)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0"}
TIMEOUT = 30
RETRY_STATUSES = {429, 500, 502, 503, 504}

FEED_COUNTERS = {
    "recruitee": lambda text: len(parse_recruitee_offers(text)),
    "teamtailor": lambda text: len(parse_teamtailor_rss(text)),
    "pinpoint": lambda text: len(parse_pinpoint_postings(text)),
    "successfactors": lambda text: len(parse_successfactors_rss(text)),
    "jazzhr": lambda text: len(parse_jazzhr_job_links(text)),
}


def read_companies(source):
    """Return {company: settings} from a scraper's source, without running the scraper."""
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Dict):
            continue
        if any(getattr(target, "id", "").lower() == "companies" for target in node.targets):
            return {
                company.value: {
                    key.value: value.value
                    for key, value in zip(settings.keys, settings.values)
                    if isinstance(value, ast.Constant)
                }
                for company, settings in zip(node.value.keys, node.value.values)
            }
    raise ValueError("no companies dictionary found")


def fetch(url, **kwargs):
    """GET, or POST when a JSON body is given. Retries once on temporary errors."""
    for attempt in range(2):
        response = requests.request(
            "POST" if "json" in kwargs else "GET",
            url,
            headers=HEADERS,
            timeout=TIMEOUT,
            **kwargs,
        )
        if response.status_code not in RETRY_STATUSES or attempt == 1:
            break
        time.sleep(5)
    response.raise_for_status()
    return response


def count_greenhouse(c):
    url = f"https://boards-api.greenhouse.io/v1/boards/{c['greenhouse_name']}/jobs"
    return len(fetch(url).json()["jobs"])


def count_lever(c):
    host = "api.eu.lever.co" if c.get("europe") else "api.lever.co"
    return len(fetch(f"https://{host}/v0/postings/{c['lever_name']}?mode=json").json())


def count_ashby(c):
    url = f"https://api.ashbyhq.com/posting-api/job-board/{c['name']}"
    return len(fetch(url).json()["jobs"])


def count_rippling(c):
    url = f"https://api.rippling.com/platform/api/ats/v2/board/{c['board_name']}/jobs"
    return fetch(url).json()["totalItems"]


def count_personio(c):
    url = f"https://{c['personio_name']}.jobs.personio.de/xml"
    return fetch(url).text.count("<position>")


def count_workday(c):
    time.sleep(1)  # Workday rate-limits across all companies
    url = f"https://{c['host']}/wday/cxs/{c['tenant']}/{c['site']}/jobs"
    body = {"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""}
    return fetch(url, json=body).json()["total"]


def count_workable(c):
    url = f"https://apply.workable.com/api/v1/widget/accounts/{c['account']}"
    return len(fetch(url).json()["jobs"])


def count_adp(c):
    url = (
        f"https://{ADP_DOMAIN}/mascsr/default/careercenter/public/events/"
        "staffing/v1/job-requisitions"
    )
    params = {"cid": c["cid"], "ccId": c["cc_id"], "locale": "en_US", "$top": 1}
    return len(fetch(url, params=params).json()["jobRequisitions"])


def count_smartrecruiters(c):
    url = f"https://api.smartrecruiters.com/v1/companies/{c['identifier']}/postings"
    return fetch(url).json()["totalFound"]


def count_feed(c):
    response = fetch(c["feed_url"])
    if c["ats"] == "bamboohr":
        return len(response.json()["result"])
    return FEED_COUNTERS[c["ats"]](response.text)


COUNTERS = {
    "greenhouse_scrapper.py": count_greenhouse,
    "lever_scrapper.py": count_lever,
    "ashbyhq.py": count_ashby,
    "rippling_scraper.py": count_rippling,
    "personio_scraper.py": count_personio,
    "workday_scraper.py": count_workday,
    "workable_scraper.py": count_workable,
    "adp_scraper.py": count_adp,
    "smartrecruiters_scraper.py": count_smartrecruiters,
    "feed_scrapers.py": count_feed,
}


def check_script(script):
    """Return (boards checked, broken lines, empty lines) for one scraper."""
    source = (Path(__file__).parent / script).read_text(encoding="utf-8")
    companies = read_companies(source)
    broken, empty = [], []
    for company, settings in companies.items():
        try:
            if COUNTERS[script](settings) == 0:
                empty.append(f"{company} ({script})")
        except (requests.RequestException, KeyError, TypeError, ValueError, SyntaxError) as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            broken.append(f"{company} ({script}): {status or repr(error)[:120]}")
    return len(companies), broken, empty


def main():
    with ThreadPoolExecutor(len(COUNTERS)) as pool:
        results = list(pool.map(check_script, COUNTERS))
    broken = [line for _, lines, _ in results for line in lines]
    empty = [line for _, _, lines in results for line in lines]

    print(f"BOARD CHECK: {sum(count for count, _, _ in results)} boards checked")
    print(f"BROKEN ({len(broken)}), these give us no jobs:")
    for line in broken:
        print(f"  - {line}")
    print(f"EMPTY ({len(empty)}), working but no open jobs; may have moved if it lasts:")
    for line in empty:
        print(f"  - {line}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
