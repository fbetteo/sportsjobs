"""Parse public job feeds into one posting shape.

Recruitee, Teamtailor, Pinpoint and SuccessFactors RSS publish every open
job, description included, in a single response. JazzHR needs a list page
plus one JobPosting JSON-LD page per job, and BambooHR a JSON list
plus one JSON detail per job. Each parser returns postings:
title, url, description_html, location, hours ("Full-time" or "Part-time"),
work_mode ("Remote", "Hybrid" or None), country and country_code (None when
the feed does not give them).
"""

import html
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit, urlunsplit

TEAMTAILOR_NS = {"tt": "https://teamtailor.com/locations"}
TITLE_WITH_LOCATION = re.compile(r"^(.*\S)\s+\(([^()]*)\)\s*$")
JAZZHR_JOB_LINK = re.compile(
    r'href="(https://[a-z0-9-]+\.applytojob\.com/apply/[A-Za-z0-9]+/([A-Za-z0-9-]+))"'
)
JSON_LD = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S
)


def _join_unique(*parts):
    cleaned = (part.strip() for part in parts if part and part.strip())
    return ", ".join(dict.fromkeys(cleaned))


def _hours(employment_type):
    if isinstance(employment_type, list):
        employment_type = " ".join(employment_type)
    code =(employment_type or "").lower().replace("_", "").replace("-", "")
    return "Part-time" if "parttime" in code else "Full-time"


def parse_recruitee_offers(text):
    postings = []
    for offer in json.loads(text).get("offers", []):
        if offer.get("status") != "published":
            continue
        description_html = offer.get("description") or ""
        if offer.get("requirements"):
            description_html += f"<h2>Requirements</h2>{offer['requirements']}"
        locations = [
            _join_unique(loc.get("city"), loc.get("state"), loc.get("country"))
            for loc in offer.get("locations") or []
        ]
        if offer.get("remote"):
            work_mode = "Remote"
        elif offer.get("hybrid"):
            work_mode = "Hybrid"
        else:
            work_mode = None
        postings.append(
            {
                "title": offer["title"].strip(),
                "url": offer["careers_url"],
                "description_html": description_html,
                "location": "; ".join(dict.fromkeys(loc for loc in locations if loc)),
                "hours": _hours(offer.get("employment_type_code")),
                "work_mode": work_mode,
                "country": offer.get("country"),
                "country_code": offer.get("country_code"),
            }
        )
    return postings


def parse_teamtailor_rss(text):
    postings = []
    for item in ET.fromstring(text).iter("item"):
        locations = [
            _join_unique(
                loc.findtext("tt:city", namespaces=TEAMTAILOR_NS),
                loc.findtext("tt:country", namespaces=TEAMTAILOR_NS),
            )
            for loc in item.findall("tt:locations/tt:location", TEAMTAILOR_NS)
        ]
        remote_status = (item.findtext("remoteStatus") or "").lower()
        postings.append(
            {
                "title": item.findtext("title").strip(),
                "url": item.findtext("link").strip(),
                "description_html": item.findtext("description") or "",
                "location": "; ".join(dict.fromkeys(loc for loc in locations if loc)),
                "hours": "Full-time",
                "work_mode": {"fully": "Remote", "hybrid": "Hybrid"}.get(remote_status),
                "country": None,
                "country_code": None,
            }
        )
    return postings


def parse_pinpoint_postings(text):
    postings = []
    for posting in json.loads(text).get("data", []):
        sections = [posting.get("description") or ""]
        for header_key, body_key in (
            ("key_responsibilities_header", "key_responsibilities"),
            ("skills_knowledge_expertise_header", "skills_knowledge_expertise"),
            ("benefits_header", "benefits"),
        ):
            if posting.get(body_key):
                sections.append(f"<h2>{posting.get(header_key) or ''}</h2>{posting[body_key]}")
        location = posting.get("location") or {}
        postings.append(
            {
                "title": posting["title"].strip(),
                "url": posting["url"],
                "description_html": "".join(sections),
                "location": _join_unique(location.get("city"), location.get("province"))
                or location.get("name")
                or "",
                "hours": _hours(posting.get("employment_type")),
                "work_mode": {"remote": "Remote", "hybrid": "Hybrid"}.get(
                    posting.get("workplace_type")
                ),
                "country": None,
                "country_code": None,
            }
        )
    return postings


def parse_successfactors_rss(text):
    """SAP SuccessFactors career sites put the location in the title: "Analyst (Manchester, GB)"."""
    postings = []
    for item in ET.fromstring(text).iter("item"):
        title = item.findtext("title").strip()
        location = ""
        match = TITLE_WITH_LOCATION.match(title)
        if match:
            title, location = match.groups()
        url = urlsplit(item.findtext("link").strip())
        postings.append(
            {
                "title": title,
                "url": urlunsplit((url.scheme, url.netloc, url.path, "", "")),
                "description_html": item.findtext("description") or "",
                "location": location,
                "hours": "Full-time",
                "work_mode": None,
                "country": None,
                "country_code": None,
            }
        )
    return postings


def parse_jazzhr_job_links(text):
    """Job links from a JazzHR list page, titled from their URL slug for keyword filtering."""
    links = {}
    for url, slug in JAZZHR_JOB_LINK.findall(text):
        links.setdefault(url, slug.replace("-", " "))
    return [{"title": title, "url": url} for url, title in links.items()]


def parse_jobposting_jsonld(text, url):
    """The schema.org JobPosting embedded in a job page, or None when there is none."""
    for block in JSON_LD.findall(text):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict) or data.get("@type") != "JobPosting":
            continue
        places = data.get("jobLocation") or []
        if isinstance(places, dict):
            places = [places]
        locations = [
            _join_unique(
                (place.get("address") or {}).get("addressLocality"),
                (place.get("address") or {}).get("addressRegion"),
                (place.get("address") or {}).get("addressCountry"),
            )
            for place in places
        ]
        return {
            "title": html.unescape(data["title"]).strip(),
            "url": url,
            "description_html": data.get("description") or "",
            "location": "; ".join(dict.fromkeys(loc for loc in locations if loc)),
            "hours": _hours(data.get("employmentType")),
            "work_mode": "Remote" if data.get("jobLocationType") == "TELECOMMUTE" else None,
            "country": None,
            "country_code": None,
        }
    return None


def parse_bamboohr_list(text, list_url):
    """Job links from a BambooHR /careers/list response; details come from <url>/detail."""
    base = urlsplit(list_url)
    return [
        {
            "title": job["jobOpeningName"].strip(),
            "url": f"{base.scheme}://{base.netloc}/careers/{job['id']}",
        }
        for job in json.loads(text).get("result", [])
    ]


def parse_bamboohr_detail(text, url):
    job = json.loads(text)["result"]["jobOpening"]
    location = job.get("location") or {}
    return {
        "title": job["jobOpeningName"].strip(),
        "url": url,
        "description_html": job.get("description") or "",
        "location": _join_unique(
            (location.get("city") or "").title(),
            location.get("state"),
            # Remote jobs leave "location" empty and give only a country here.
            location.get("addressCountry") or (job.get("atsLocation") or {}).get("country"),
        ),
        "hours": _hours(job.get("employmentStatusLabel")),
        "work_mode": None,
        "country": None,
        "country_code": None,
    }
