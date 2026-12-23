### Ashbyhq

import requests
from bs4 import BeautifulSoup, NavigableString, Tag
import html

from geopy.geocoders import Nominatim

import os
from pyairtable import Api
import requests
import requests.auth
import re
from dotenv import load_dotenv, find_dotenv
import markdownify
from job_titles import TECH_TITLE_KEYWORDS, title_matches_keywords
from utils import (
    is_remote_global,
    add_job_area,
    search_for_png_image,
    extract_salary,
    find_country,
)
from hetzner_utils import (
    start_postgres_connection,
    get_recent_urls,
    get_skills,
    insert_records,
)

os.getcwd()
from datetime import datetime

# load_dotenv(find_dotenv("C:/Users/Franco/Desktop/data_science/redditbot/.env"))

# AIRTABLE_TOKEN = os.getenv("AIRTABLE_TOKEN")
# AIRTABLE_BASE = os.getenv("AIRTABLE_BASE")
# AIRTABLE_JOBS_TABLE = os.getenv("AIRTABLE_JOBS_TABLE")

# api = Api(AIRTABLE_TOKEN)
# table = api.table(AIRTABLE_BASE, AIRTABLE_JOBS_TABLE)

conn = start_postgres_connection()

# URLS POSTED IN THE LAST MONTH
# all = table.all(formula="{days_since_uploaded} < 30")
# recent_urls = [record["fields"]["url"] for record in all]
try:
    with conn as conn:
        recent_urls = get_recent_urls(conn)

        # LIST OF SKILLS AVAILABLE IN AIRTABLE
        # skills_column = [field for field in table.schema().fields if field.name == "skills"]
        # skills = [skill.name for skill in skills_column[0].options.choices]

        skills = get_skills(conn)

        # skill_to_remove = [
        #     "Data",
        #     "Media",
        #     "IT",
        #     "Sports",
        #     "Manager",
        #     "Gaming",
        #     "Social Media",
        #     "baseball",
        #     "kpi",
        #     "Networks",
        #     "Excel",
        #     "Powerpoint",
        #     "Analytics",
        #     "Statistics",
        # ]

        # for skill in skill_to_remove:
        #     skills.remove(skill)

        # skills_to_list_in_site = skills + skill_to_remove

        skills_to_search = [
            "Devops",
            "Machine Learning",
            "Data Science",
            "Data Scientist",
            "Data Analytics",
            "Business Intelligence",
            "Bayesian",
            "Data Engineering",
            "Data Engineer",
            "MLOps",
            "ETL",
            "DBT",
            "Sports Analytics",
            "Data Visualization",
            "A/B testing",
            "Tableau",
            "Power BI",
        ]

        skills = skills + skills_to_search

        now = datetime.now()
        current_time = now.strftime("%Y-%m-%d")

        # find which companies post on lever
        # loop and extract postings related to Sports
        # post them if they are not on airtable
        # if they are on airtable, update the last updated date MAYBE

        # response = requests.get(
        #     f"https://api.ashbyhq.com/posting-api/job-board/sleeper?includeCompensation=true"
        # )

        # response.json()["jobs"][0]

        # decoded = html.unescape(asd.json()["jobs"][0]["content"])
        # soup = BeautifulSoup(decoded, "html.parser")
        # markdown_text = html_to_markdown(soup)
        # def clean_location(location):
        #     location = location.lower()
        #     location = location.split("/")[0]
        #     location = location.split("-")[0]
        #     location = location.split("or")[0]
        #     location = location.replace("remote", "")
        #     location = location.replace("hybrid", "")
        #     location = location.replace("in office", "")
        #     return location

        # def find_country(location_str):
        #     location_str = clean_location(location_str)
        #     geolocator = Nominatim(user_agent="sportsjobs")
        #     location = geolocator.geocode(
        #         location_str, exactly_one=True, addressdetails=True, language="en"
        #     )

        #     if location:
        #         # Access the address dictionary
        #         address = location.raw.get("address", {})
        #         # Get the country
        #         country = address.get("country", "Country not found")
        #         return country
        #     else:
        #         return "united states"

        # Example usage

        def html_to_markdown(element):
            if isinstance(element, NavigableString):
                return str(element).strip() + " "
            elif isinstance(element, Tag):
                if element.name == "ul":
                    return (
                        "\n".join(
                            [
                                f"* {html_to_markdown(item)}"
                                for item in element.find_all("li")
                            ]
                        )
                        + "\n"
                    )
                elif element.name == "ol":
                    return "\n".join(
                        [
                            f"1. {html_to_markdown(item)}"
                            for item in element.find_all("li")
                        ]
                    )
                else:
                    # Recursively process other tags
                    return "".join(
                        html_to_markdown(child) for child in element.children
                    ).strip()
            return ""

        companies = {
            "Sleeper": {
                "name": "sleeper",
                "logo": [
                    {
                        "url": "https://play-lh.googleusercontent.com/L5sDy5zFKKLLMndpR7wJfD3aum4w0FVL_rRK6W1t9T5-d4BYc-4A7LTXa2nGeP62TCo",
                        "filename": "sleeper.png",
                    }
                ],
            },
            "Hawk-Eye Innovations": {
                "name": "hawkeyeinnovations",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/4f986611-16b6-40b0-a7c5-f32d9f756a83/05af0471-fb28-42f9-a8f8-3d31bea1a45a.png",
                        "filename": "hawk-eye-innovations.png",
                    }
                ],
            },
            "Sorare": {
                "name": "Sorare",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/04de55dd-d142-4ba7-ba52-70b026fe4c90/319269e8-b78f-4df7-927f-8213f12d757d.png",
                        "filename": "sorare.png",
                    }
                ],
            },
            "GameChanger": {
                "name": "gamechanger",
                "logo": [],
            },
            "Beyondsports": {
                "name": "beyondsports",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/8291de43-863d-4596-9247-b509a7d53b5b/eccfa951-7978-4b57-8d39-ab61bd7da60a/93134029-690f-49f8-944b-f671133812da.png",
                        "filename": "beyondsports.png",
                    }
                ],
            },
            "LIV-golf": {
                "name": "LIV-golf",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/d15080ba-019e-4291-b2c9-ed9999729018/a6a20431-b5ae-468c-b39f-979e56034bd7/55356c92-17dd-4674-b274-06bb4143de01.png",
                        "filename": "liv-golf.png",
                    }
                ],
            },
            "Flosports": {
                "name": "flosports",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/08c3e766-02ea-4c1c-a159-5da52a4dda84/c6d0616f-4dde-41cb-b87f-971da689fd21/e3de9f86-d408-456f-aad6-e69c6e944ac9.png",
                        "filename": "flosports.png",
                    }
                ],
            },
            "Playson": {
                "name": "playson",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/096be22c-a56d-4f1f-a5fd-f07d907f5f0b/312884e1-0e7b-4d6b-927d-2cbecc531669/828c48c9-ea1e-4cf4-aa06-416745c93ef0.png",
                        "filename": "playson.png",
                    }
                ],
            },
            "smarkets": {
                "name": "smarkets",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/c7affbdb-3281-4464-90f9-7edfb6170e07/43a1cba7-c354-49a8-ba61-0c5efd4c0735/01c6d6d3-c384-47fc-866a-abd13239615a.png",
                        "filename": "smarkets.png",
                    }
                ],
            },
            "owl": {
                "name": "owl",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/27ced354-de86-42b7-b04c-e7808a0a8da5/1a37d1fc-1e0a-4aec-aeed-1f198c95b120/97c8cf41-75aa-4190-883c-bd73e30b62e9.png",
                        "filename": "owl.png",
                    }
                ],
            },
            "polymarket": {
                "name": "polymarket",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/ce2d62cc-71e2-459e-9158-e8d399cc6d8e/a875bd7c-50f0-48f3-92e7-9754a2892b9c/76b01afb-8c2b-4bae-b0a8-c505c586ac20.png",
                        "filename": "polymarket.png",
                    }
                ],
            },
            "midnite": {
                "name": "midnite",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/e1293fae-cd73-4cfa-a820-06c925488ea6/d78879e5-086c-4e9d-aaaa-7acca97e05a9/3a1cb2a2-bf6e-405f-a016-60506d459202.png",
                        "filename": "midnite.png",
                    }
                ],
            },
            "leovegasgroup": {
                "name": "leovegasgroup",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-wordmark/2b8d8782-f8f5-4822-8c49-712ee7af69f9/7e299412-9efe-45b2-8f31-fc85730c35a6/cc550f63-cccc-40d8-8cdf-ec18ac56f6f6.png",
                        "filename": "leovegasgroup.png",
                    }
                ],
            },
            "Teamworks": {
                "name": "teamworks",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/37fa69f8-6e80-41d9-9aa9-2c41fc234d01/b7e1cb5d-01ab-43ca-a65e-7abdda122f01/f74a4467-a72d-4b34-9552-8e8e75a54e3f.png",
                        "filename": "teamworks.png",
                    }
                ],
            },
            "Kalshi": {
                "name": "kalshi",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/35471f60-f9f5-484e-a92e-1779998fc78a/a77b52c5-2733-4d92-92a2-7f0432d611f4/b75382cf-f21d-4202-871f-6e6c8b0ee7d7.png",
                        "filename": "kalshi.png",
                    }
                ],
            },
            "Novig": {
                "name": "novig",
                "logo": [
                    {
                        "url": "https://www.google.com/s2/favicons?domain=novig.us&sz=256",
                        "filename": "novig.png",
                    }
                ],
            },
            "Whoop": {
                "name": "whoop",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/0c2479be-fdf3-4a72-8b2b-15ad55cdbb57/22e6d694-a638-407a-96c7-6257c5497dfa/0e1041dc-3c52-4b4d-ac49-af6be0a903d4.png",
                        "filename": "whoop.png",
                    }
                ],
            },
            "Strava": {
                "name": "strava",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/2d7d8d0b-d7b3-4a26-9f4b-8d1ddf38a818/f94f1477-1a87-4d45-a2d5-0c3bf2674dd0/a6944541-1638-499a-b513-6fb61d965538.png",
                        "filename": "strava.png",
                    }
                ],
            },
            "Runna": {
                "name": "runna",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/2d7d8d0b-d7b3-4a26-9f4b-8d1ddf38a818/1b7aafdb-c4a6-4b31-83b7-7112333a86af/6b8cfbd7-fe8a-4973-aa31-c24d94a4d08a.png",
                        "filename": "runna.png",
                    }
                ],
            },
            "GR8 Tech": {
                "name": "GR8-TECH",
                "logo": [
                    {
                        "url": "https://www.google.com/s2/favicons?domain=gr8.tech&sz=256",
                        "filename": "gr8tech.png",
                    }
                ],
            },
            "Fnatic": {
                "name": "fnatic",
                "logo": [
                    {
                        "url": "https://www.google.com/s2/favicons?domain=fnatic.com&sz=256",
                        "filename": "fnatic.png",
                    }
                ],
            },
            "Tonal": {
                "name": "tonal",
                "logo": [
                    {
                        "url": "https://app.ashbyhq.com/api/images/org-theme-logo/2c44b54e-aba2-4ebf-87fd-5a3895240a98/f2d71a8e-e0fd-40c8-991c-2935b8fe3be5/c2b097bd-5658-4f5b-8413-fa1b138cc3de.png",
                        "filename": "tonal.png",
                    }
                ],
            },
        }

        for company, attributes in companies.items():

            response = requests.get(
                f"https://api.ashbyhq.com/posting-api/job-board/{attributes['name']}?jobsincludeCompensation=true"
            )

            if response.status_code != 200:
                print(f"Error {response.status_code} for {company}")
                continue
            for job in response.json()["jobs"]:
                if not title_matches_keywords(job["title"], TECH_TITLE_KEYWORDS):
                    continue

                description = job["descriptionHtml"]
                # list_text = ""
                # for list_topics in job["lists"]:

                #     for k, v in list_topics.items():
                #         v = v.replace("<li>", "* ").replace("</li>", "  \n")
                #         list_text += v + "\n"

                # soup = BeautifulSoup(list_text, "html.parser")
                # soup_parsed = soup.get_text()
                # decoded = html.unescape(description)
                # soup = BeautifulSoup(decoded, "html.parser")

                # full_description = f"""{soup.get_text()}"""
                # full_description = description
                full_description = markdownify.markdownify(
                    description, heading_style="ATX"
                )

                # Just techinical skills we want to filter by
                pattern = r"\b(?:" + "|".join(skills_to_search) + r")\b"
                skills_required = [
                    skill.lower()
                    for skill in set(
                        re.findall(
                            pattern,
                            full_description + " " + job["title"],
                            re.IGNORECASE,
                        )
                    )
                ]
                skills_required_format = [
                    skill for skill in skills if skill.lower() in skills_required
                ]

                none_skill = len(skills_required) < 2

                if (job["jobUrl"] in recent_urls) or (none_skill):
                    continue

                # Duplicate but to add all skills. I should create a function to avoid duplicating.
                pattern = r"\b(?:" + "|".join(skills) + r")\b"
                skills_required = [
                    skill.lower()
                    for skill in set(
                        re.findall(
                            pattern,
                            full_description + " " + job["title"],
                            re.IGNORECASE,
                        )
                    )
                ]
                skills_required_format = [
                    skill for skill in skills if skill.lower() in skills_required
                ]

                title = job["title"]
                createdAt = job["publishedAt"]
                url = job["jobUrl"]
                location = job["location"]

                country_info = find_country(location)
                country = country_info["country"]
                country_code = country_info["country_code"]

                if (
                    ("remote" in location.lower())
                    | ("remote" in title.lower())
                    | ("remote" in full_description.lower())
                ):
                    accepts_remote = "Yes"
                else:
                    accepts_remote = "No"

                if job["isRemote"]:
                    accepts_remote = "Yes"
                # workplaceType = job["workplaceType"]
                # if workplaceType.upper() == "REMOTE":
                #     accepts_remote = "Yes"
                # else:
                #     accepts_remote = "No"
                remote_office = is_remote_global(full_description)

                job_area = add_job_area(skills_required_format)

                if re.search(
                    r"\b(?:intern|internship|internships)\b",
                    title,
                    re.IGNORECASE,
                ):
                    seniority = "Internship"
                elif re.search(r"\b(?:junior)\b", title, re.IGNORECASE):
                    seniority = "Junior"
                else:
                    seniority = "With Experience"

                # hours = job["categories"].get("commitment", "Fulltime")
                hours = job.get("employmentType", "Fulltime")

                if re.search(
                    r"\b(?:part time|parttime)\b",
                    title + " " + description,
                    re.IGNORECASE,
                ):
                    hours = "Part time"

                if hours in ["Full-time", "FullTime"]:
                    hours = "Fulltime"

                if hours in ["Part-time", "Parttime"]:
                    hours = "Part time"

                if hours != "Part time" and hours != "Fulltime":
                    hours = "Fulltime"
                # CHANGE THIS FOR GET_HOURS IN UTILS. I'M WORKING ON ANOTHER THING BUT I SHOULD CHECK THIS

                # Industry
                industry = []
                if re.search(
                    r"\b(?:sports betting|betting|gambling)\b",
                    title + " " + description,
                    re.IGNORECASE,
                ):
                    industry += ["Betting"]
                elif re.search(
                    r"\b(?:esports|esport)\b", title + " " + description, re.IGNORECASE
                ):
                    industry += ["Esports"]
                else:
                    industry += ["Sports"]

                # Sport
                sport_list = []
                if re.search(
                    r"\b(?:basketball|nba)\b",
                    title + " " + description,
                    re.IGNORECASE,
                ):
                    sport_list += ["Basketball"]
                elif re.search(
                    r"\b(?:football|NFL)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Football - NFL"]
                elif re.search(
                    r"\b(?:football|soccer|MLS)\b",
                    title + " " + description,
                    re.IGNORECASE,
                ):
                    sport_list += ["Football - Soccer"]
                elif re.search(
                    r"\b(?:baseball|MLB)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Baseball"]
                elif re.search(
                    r"\b(?:hockey|NHL)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Hockey"]
                elif re.search(
                    r"\b(?:golf|PGA)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Golf"]
                elif re.search(
                    r"\b(?:tennis|ATP)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Tennis"]
                elif re.search(
                    r"\b(?:rugby|NRL)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Rugby"]
                elif re.search(
                    r"\b(?:mma|ufc)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["MMA"]
                elif re.search(
                    r"\b(?:boxing)\b", title + " " + description, re.IGNORECASE
                ):
                    sport_list += ["Boxing"]

                logo = attributes.get("logo", [])
                if len(logo) == 0:
                    google_logo = search_for_png_image(company)
                    if google_logo:
                        logo = google_logo
                    else:
                        logo = []

                if len(logo) > 0:
                    logo_permanent_url = logo[0]["url"]
                else:
                    logo_permanent_url = ""

                try:
                    salary = extract_salary(full_description)[0]
                except:
                    salary = ""

                # record = {
                #     "Name": title,
                #     "validated": True,
                #     "Status": "Open",
                #     "Start date": current_time,
                #     "url": url,
                #     "location": location,
                #     "country": country,
                #     "country_code": country_code,
                #     "seniority": seniority,
                #     "desciption": full_description,
                #     "sport_list": sport_list,
                #     "skills": skills_required_format,
                #     "remote": accepts_remote,
                #     "remote_office": remote_office,
                #     "job_area": job_area,
                #     "salary": str(salary),
                #     "language": ["English"],
                #     "company": company,
                #     "industry": industry,
                #     "type": ["Permanent"],
                #     "hours": [hours],
                #     "logo": logo,
                #     "logo_permanent_url": logo_permanent_url,
                #     "SEO:Index": "1",
                # }
                # table.create(record)
                record = {
                    "name": title,
                    "status": "Open",
                    "start_date": current_time,
                    "url": url,
                    "location": location,
                    "country": country,
                    "country_code": country_code,
                    "seniority": seniority,
                    "description": full_description,
                    "sport_list": sport_list[0] if sport_list else None,
                    "skills": skills_required_format,
                    "job_area": job_area,
                    "remote": accepts_remote,
                    "remote_office": remote_office,
                    "salary": str(salary),
                    "language": ["English"],
                    "company": company,
                    "industry": industry[0] if industry else None,
                    "job_type": "Permanent",
                    "hours": hours,
                    "logo_permanent_url": logo_permanent_url,
                    "post_duration": 30,
                    "post_tier": "Free",
                    "featured": "1 - regular",
                    "creation_date": now,
                }

                insert_records(conn, "jobs", record)
except Exception as e:
    print(f"Error occurred: {e}")
finally:
    # Ensure the connection is closed if still open
    if conn and conn.closed == 0:
        conn.close()
        print("Connection closed.")
