### Greenhouse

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

from utils import is_remote_global, add_job_area, search_for_png_image, find_country
from job_titles import TECH_TITLE_KEYWORDS, title_matches_keywords
import markdownify
import utils
from hetzner_utils import (
    start_postgres_connection,
    get_recent_urls,
    get_skills,
    insert_records,
)

from datetime import datetime

os.getcwd()

# load_dotenv(find_dotenv("C:/Users/Franco/Desktop/data_science/redditbot/.env"))

AIRTABLE_TOKEN = os.getenv("AIRTABLE_TOKEN")
AIRTABLE_BASE = os.getenv("AIRTABLE_BASE")
AIRTABLE_JOBS_TABLE = os.getenv("AIRTABLE_JOBS_TABLE")

api = Api(AIRTABLE_TOKEN)
table = api.table(AIRTABLE_BASE, AIRTABLE_JOBS_TABLE)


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
            "AI",
        ]

        skills = skills + skills_to_search

        now = datetime.now()
        current_time = now.strftime("%Y-%m-%d")

        # find which companies post on lever
        # loop and extract postings related to Sports
        # post them if they are not on airtable
        # if they are on airtable, update the last updated date MAYBE

        # response = requests.get(
        #     f"https://boards-api.greenhouse.io/v1/boards/majorleaguebaseball/jobs?content=true"
        # )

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
            "The Score": {
                "greenhouse_name": "penninteractive",
                "logo": [
                    {
                        "url": "https://play-lh.googleusercontent.com/dDjFtNHe0GExF_0ldvkanmLP3MR3khTepvsn_HrlwsKX7-50itYY3YT1ohxsvmyhcg",
                        "filename": "theScore.png",
                    }
                ],
            },
            "Urban Sports Club": {
                "greenhouse_name": "urbansportsclub",
                "logo": [
                    {
                        "url": "https://s2-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/761/500/resized/1616171296475.jpeg?1633091741",
                        "filename": "urban_sports_club.png",
                    }
                ],
            },
            "Onyx Odds": {
                "greenhouse_name": "onyxodds",
                "logo": [
                    {
                        "url": "https://cdn.sanity.io/images/ki9n552h/production/21474d3b8ab0cdc1ff0f0b14446d7b978be54c02-1200x623.png?w=1200&q=85&auto=format",
                        "filename": "onyx_odds.png",
                    }
                ],
            },
            "Biocore": {
                "greenhouse_name": "biomechanicsconsultingandresearchllc",
                "logo": [
                    {
                        "url": "https://s8-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/214/300/original/biocore-logo-sig.png?1718205880",
                        "filename": "biocore.png",
                    }
                ],
            },
            "Genius Sports": {
                "greenhouse_name": "geniussports",
                "logo": [
                    {
                        "url": "https://media.licdn.com/dms/image/v2/C4D0BAQECVe0MtzRTyw/company-logo_200_200/company-logo_200_200/0/1630542077380/geniussports_logo?e=2147483647&v=beta&t=RZaFIXUp2oosgnBrjfh2IADIcC6GG6Y-ESK9o26rEBg",
                        "filename": "genius_sports.png",
                    }
                ],
            },
            "Golden State Warriors": {
                "greenhouse_name": "goldenstatewarriors",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/en/thumb/0/01/Golden_State_Warriors_logo.svg/1200px-Golden_State_Warriors_logo.svg.png",
                        "filename": "golden_state_warriors.png",
                    }
                ],
            },
            "UnderDog Fantasy": {
                "greenhouse_name": "underdog",
                "logo": [
                    {
                        "url": "https://media.licdn.com/dms/image/v2/D4E0BAQHd9DxN9YVoyg/company-logo_200_200/company-logo_200_200/0/1738175556198/underdogfantasy_logo?e=2147483647&v=beta&t=J189bhu5Y-PUU2hRy3MJiS8sIYjzPpeK8Zmg-u0qSFw",
                        "filename": "underdog_fantasy.png",
                    }
                ],
            },
            # "Zelus Analytics": {
            #     "greenhouse_name": "zelusanalytics",
            #     "logo": [
            #         {
            #             "url": "https://media.licdn.com/dms/image/C4D0BAQGpEcNUokAFNA/company-logo_200_200/0/1630558648297/zelus_analytics_logo?e=2147483647&v=beta&t=GbnYvq4etaKk26yby2FgevjeLQBsR7oAY5AcX9sTM0I",
            #             "filename": "zelus_analytics.png",
            #         }
            #     ],
            # },
            "Barstool Sports": {
                "greenhouse_name": "barstoolsports",
                "logo": [
                    {
                        "url": "https://www.barstoolsports.com/static/images/logo-white.png",
                        "filename": "barstool_sports.png",
                    }
                ],
            },
            # "Lear Field": {
            #     "greenhouse_name": "learfield",
            #     "logo": [
            #         {
            #             "url": "https://cdn.learfield.com/wp-content/uploads/2023/12/Learfield_Logo_White-1.png",
            #             "filename": "lear_field.png",
            #         }
            #     ],
            # },
            "Excel Sports Management": {
                "greenhouse_name": "excelsportsmanagement",
                "logo": [
                    {
                        "url": "https://s5-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/440/800/resized/EXCEL_SPORTS_MANAGEMENT__LLC-1553200528-85460.png?1665090576",
                        "filename": "excelsportsmanagement.png",
                    }
                ],
            },
            "Monumental Sports & Entertainment": {
                "greenhouse_name": "monumentalsports",
                "logo": [
                    {
                        "url": "https://s7-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/381/000/resized/Monumental-Logo-Large-Light-Background.png?1701188822",
                        "filename": "monumental_sports_entertainment.png",
                    }
                ],
            },
            "FanDuel": {
                "greenhouse_name": "fanduel",
                "logo": [
                    {
                        "url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABwAAAAcCAMAAABF0y+mAAAAbFBMVEUAce4Ab+4AbO4Aau0AaO0AZu0AZO0ddu55o/Kqw/XG1/ja5fnm7fqzyfYAX+27zvcnee6eu/T///3///xZkfFll/E7gvDD1Pj9//zt8/sAVOz2+fyQsvRAhPDf6PmFqvNunfKauPQAWuwAY+1/YJLWAAABKUlEQVR4Aa2RRaIDIRBEYbDRSDEaHbn/HX9Dx2X1UxvkNVSL+L9korSxSmiVyBeirEuzvCir1TpLN1bJOzJuWwLwHnUDUrl15oJl2xHoSX7YFWHjga5laveIBMDW4Rq3twwHOgL5oaHoY3PIAYIDQ3PyPc7GxDQpaWPO6P3JRKg7gmMilU44iWQk2Om4VxPts7k95GemOqPoSXG2NcGhAJAyXEqC9aUWExLw/fVCtqA9W7IpyYNrM5Vny9u/pC7lhwLXT24mfj2zo+3oUC5MOHcKblTMvQn7kQM5OrbUhSa44F7Yx5FtYseklEns5eZppOpMFFvtIkuVeJKt0Pt83gdWWfGipYMf5jCDjjN9pmvATUDF7JUeMG1wsOKj9LEzrRJfJDU17yf6A4tMGL31Dd89AAAAAElFTkSuQmCC",
                        "filename": "fanduel.png",
                    }
                ],
            },
            "Swish Analytics": {
                "greenhouse_name": "swishanalytics",
                "logo": [
                    {
                        "url": "https://s5-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/119/500/resized/Swish-Logo-2023-Black-Square-2.jpg?1693486896",
                        "filename": "swish_analytics.png",
                    }
                ],
            },
            "Catapult Sports": {
                "greenhouse_name": "catapultsports",
                "logo": [
                    {
                        "url": "https://recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/000/010/502/resized/Catapult_logo_-_black.png?1634256060",
                        "filename": "catapult_sports.png",
                    }
                ],
            },
            "Kaizen Gaming": {
                "greenhouse_name": "kaizengaming",
                "logo": [
                    {
                        "url": "https://productioncms.kaizengaming.com/uploads/header_Logo_b1c17ae784.svg",
                        "filename": "kaizen_gaming.png",
                    }
                ],
            },
            "The Florida Panthers": {
                "greenhouse_name": "thefloridapanthers",
                "logo": [
                    {
                        "url": "https://s6-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/048/500/resized/panthers_logo_2.png?1672848760",
                        "filename": "florida_panthers.png",
                    }
                ],
            },
            "MLB": {
                "greenhouse_name": "majorleaguebaseball",
                "logo": [
                    {
                        "url": "https://images.ctfassets.net/iiozhi00a8lc/VtQp1Uvhf7RPuqOjXgk2N/3527993b96002b528239944121b9c512/1.svg",
                        "filename": "mlb.png",
                    }
                ],
            },
            "Second Spectrum": {
                "greenhouse_name": "secondspectrum",
                "logo": [
                    {
                        "url": "",
                        "filename": "second_spectrum.png",
                    }
                ],
            },
            # "Tempus Ex": {
            #     "greenhouse_name": "txm",
            #     "logo": [
            #         {
            #             "url": "https://s3-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/014/700/resized/txm-logo.png?1619552318",
            #             "filename": "tempus_ex.png",
            #         }
            #     ],
            # },
            "Wargaming": {
                "greenhouse_name": "wargamingen",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/en/thumb/f/fa/Wargaming_logo.svg/220px-Wargaming_logo.svg.png",
                        "filename": "wargaming.png",
                    }
                ],
            },
            "Epic Games": {
                "greenhouse_name": "epicgames",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/31/Epic_Games_logo.svg/150px-Epic_Games_logo.svg.png",
                        "filename": "epicgames.png",
                    }
                ],
            },
            "Los Angeles Clippers": {
                "greenhouse_name": "laclippers",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/en/thumb/e/ed/Los_Angeles_Clippers_%282024%29.svg/220px-Los_Angeles_Clippers_%282024%29.svg.png",
                        "filename": "laclippers.png",
                    }
                ],
            },
            "Madison Square Garden": {
                "greenhouse_name": "msgsports",
                "logo": [
                    {
                        "url": "https://www.msgsports.com/wp-content/uploads/2020/03/MadisonSquareGarden_Sports_Logo_White.png",
                        "filename": "msg.png",
                    }
                ],
            },
            "NFL": {
                "greenhouse_name": "nflcareers",
                "logo": [
                    {
                        "url": "https://s8-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/029/800/resized/LOGO.png?1716219119",
                        "filename": "nfl.png",
                    }
                ],
            },
            "Philadelphia Eagles": {
                "greenhouse_name": "philadelphiaeagles",
                "logo": [
                    {
                        "url": "https://s6-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/224/900/resized/Diving_Eagle_Head.jpg?1678976564",
                        "filename": "philadelphia_eagles.png",
                    }
                ],
            },
            "Philadelphia Phillies": {
                "greenhouse_name": "philadelphiaphilliesrddepartment",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/en/thumb/f/f0/Philadelphia_Phillies_%282019%29_logo.svg/169px-Philadelphia_Phillies_%282019%29_logo.svg.png",
                        "filename": "philadelphia_phillies.png",
                    }
                ],
            },
            "Denver Broncos": {
                "greenhouse_name": "denverbroncosteamllc",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/en/thumb/4/44/Denver_Broncos_logo.svg/250px-Denver_Broncos_logo.svg.png",
                        "filename": "denver_broncos.png",
                    }
                ],
            },
            "Gympass": {
                "greenhouse_name": "gympass",
                "logo": [
                    {
                        "url": "https://s2-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/188/200/original/vertical-complete-logo-black_-_copia.png?1741191495",
                        "filename": "gympass.png",
                    }
                ],
            },
            "LA2028": {
                "greenhouse_name": "la2028",
                "logo": [
                    {
                        "url": "https://s3-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/127/700/original/LA28_Dual_Emblem_GradientScript_Prism.png?1644376425",
                        "filename": "la2028.png",
                    }
                ],
            },
            "FC Cincinnati": {
                "greenhouse_name": "fccincinnati",
                "logo": [
                    {
                        "url": "https://s3-recruiting.cdn.greenhouse.io/job_board_renderer/job_board_configurations/banners/400/017/600/original/Banner.png?1722460301",
                        "filename": "fccincinnati.png",
                    }
                ],
            },
            "Cleveland Guardians": {
                "greenhouse_name": "clevelandguardiansbops",
                "logo": [
                    {
                        "url": "https://s2-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/664/000/original/Diamond_C_FC_onLight.png?1637335497",
                        "filename": "clevelandguardiansbops.png",
                    }
                ],
            },
            "Hudl": {
                "greenhouse_name": "hudl",
                "logo": [
                    {
                        "url": "https://recruiting.cdn.greenhouse.io/job_board_renderer/job_board_configurations/banners/000/000/729/original/Greenhouse_JobPost_Header.png?1742397631",
                        "filename": "hudl.png",
                    }
                ],
            },
            "Headspace": {
                "greenhouse_name": "hs",
                "logo": [
                    {
                        "url": "https://recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/000/013/260/original/headspace-logo-RGB-primary.png?1737157141",
                        "filename": "headspace.png",
                    }
                ],
            },
            "Detroit Lions": {
                "greenhouse_name": "detroitlions",
                "logo": [
                    {
                        "url": "https://s5-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/384/500/original/Logo.jpeg?1661888077",
                        "filename": "detroitlions.png",
                    }
                ],
            },
            "beat81": {
                "greenhouse_name": "beat81",
                "logo": [
                    {
                        "url": "https://s101-recruiting.cdn.greenhouse.io/job_board_renderer/job_board_configurations/banners/400/207/110/original/Copy_of_Beat81_Logo_-_Red.png?1739812311",
                        "filename": "beat81.png",
                    }
                ],
            },
            "vgw": {
                "greenhouse_name": "vgw",
                "logo": [
                    {
                        "url": "https://s2-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/188/800/original/VGW_MainLogo_WLG_COL_POS.png?1718086906",
                        "filename": "vgw.png",
                    }
                ],
            },
            "2k": {
                "greenhouse_name": "2k",
                "logo": [
                    {
                        "url": "https://s3-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/269/700/original/2K_Logo_Red_solid.png?1742487450",
                        "filename": "2k.png",
                    }
                ],
            },
            "playstation": {
                "greenhouse_name": "sonyinteractiveentertainmentglobal",
                "logo": [
                    {
                        "url": "https://s4-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/015/800/original/Screenshot_2026-04-16_at_10.37.35%E2%80%AFAM.png?1777987163",
                        "filename": "playstation.png",
                    }
                ],
            },
            "seatgeek": {
                "greenhouse_name": "seatgeek",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fd/Seatgeek_logo.svg/500px-Seatgeek_logo.svg.png",
                        "filename": "seatgeek.png",
                    }
                ],
            },
            "gr8tech": {
                "greenhouse_name": "gr8tech",
                "logo": [
                    {
                        "url": "https://s101-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/140/610/original/Avatar_Eight_New_4.png?1779116548",
                        "filename": "gr8tech.png",
                    }
                ],
            },
            "super": {
                "greenhouse_name": "super",
                "logo": [
                    {
                        "url": "https://s101-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/134/810/original/Super-Logo.jpg?1765813793",
                        "filename": "super.png",
                    }
                ],
            },
            "sportygroup": {
                "greenhouse_name": "sportygroup",
                "logo": [
                    {
                        "url": "https://s101-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/346/210/original/sportylogo.png?1768474368",
                        "filename": "sportygroup.png",
                    }
                ],
            },
            "Fanatics": {
                "greenhouse_name": "fanaticsinc",
                "logo": [
                    {
                        "url": "https://s9-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/259/400/original/Fanatics_Logo.png?1765303057",
                        "filename": "fanatics.png",
                    }
                ],
            },
            "Fanatics Collectibles": {
                "greenhouse_name": "fanaticscollectibles",
                "logo": [
                    {
                        "url": "https://s9-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/319/900/original/Fanatics_Logo.png?1765302944",
                        "filename": "fanatics_collectibles.png",
                    }
                ],
            },
            "GameTime": {
                "greenhouse_name": "gametimeunited",
                "logo": [
                    {
                        "url": "https://s8-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/362/700/original/Logo_Web-05_(2).jpg?1728352774",
                        "filename": "gametime.png",
                    }
                ],
            },
            "PlayOn! Sports": {
                "greenhouse_name": "playonsports",
                "logo": [
                    {
                        "url": "https://s9-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/692/400/original/Logo.png?1785459221",
                        "filename": "playonsports.png",
                    }
                ],
            },
            "PrizePicks": {
                "greenhouse_name": "prizepicks",
                "logo": [
                    {
                        "url": "https://www.google.com/s2/favicons?domain=prizepicks.com&sz=256",
                        "filename": "prizepicks.png",
                    }
                ],
            },
            "KINEXON": {
                "greenhouse_name": "kinexon",
                "logo": [
                    {
                        "url": "https://www.google.com/s2/favicons?domain=kinexon.com&sz=256",
                        "filename": "kinexon.png",
                    }
                ],
            },
            "Baltimore Orioles": {
                "greenhouse_name": "baltimoreorioles",
                "logo": [
                    {
                        "url": "https://s4-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/653/300/original/Orioles_logo.png?1636050132",
                        "filename": "baltimore_orioles.png",
                    }
                ],
            },
            "Betsson": {
                "greenhouse_name": "betsson",
                "logo": [
                    {
                        "url": "https://recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/000/008/427/original/Betsson_Group__Logo_1_(1).png?1751287131",
                        "filename": "betsson.png",
                    }
                ],
            },
            "Rush Street Interactive": {
                "greenhouse_name": "rushstreetinteractive",
                "logo": [
                    {
                        "url": "https://s4-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/631/600/original/rsi2020_(2).jpg?1649830938",
                        "filename": "rush_street_interactive.png",
                    }
                ],
            },
            "Oura": {
                "greenhouse_name": "oura",
                "logo": [
                    {
                        "url": "https://s9-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/115/400/original/Logo-oura-blue_2x.png?1753726744",
                        "filename": "oura.png",
                    }
                ],
            },
            "Peloton": {
                "greenhouse_name": "peloton",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/4/42/Peloton_%28Unternehmen%29_logo.svg",
                        "filename": "peloton.svg",
                    }
                ],
            },
            "Zwift": {
                "greenhouse_name": "zwift",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/a/af/Zwift_Logo.png",
                        "filename": "zwift.png",
                    }
                ],
            },
            "Riot Games": {
                "greenhouse_name": "riotgames",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/c/cb/Riot_Games_2022_wordmark.svg",
                        "filename": "riot_games.svg",
                    }
                ],
            },
            "On": {
                "greenhouse_name": "onrunning",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/9/92/On-cloud-logo-white-background.svg",
                        "filename": "on_running.svg",
                    }
                ],
            },
            "Fubo": {
                "greenhouse_name": "fubotv",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/f/f2/Fubo_2023_Logo.png",
                        "filename": "fubo.png",
                    }
                ],
            },
            "gruns": {
                "greenhouse_name": "gruns",
                "logo": [
                    {
                        "url": "https://s8-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/375/800/original/Group_2.png?1730954035",
                        "filename": "gruns.png",
                    }
                ],
            },
            "AXS": {
                "greenhouse_name": "axs",
                "logo": [
                    {
                        "url": "https://s2-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/905/000/original/axs_blue_1x.png?1627679111",
                        "filename": "axs.png",
                    }
                ],
            },
            "iFIT": {
                "greenhouse_name": "ifit",
                "logo": [
                    {
                        "url": "https://www.ifit.com/apple-icon.png",
                        "filename": "ifit.png",
                    }
                ],
            },
            "ClassPass": {
                "greenhouse_name": "classpass",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/6/68/ClassPass_logo_%282026%29.png",
                        "filename": "classpass.png",
                    }
                ],
            },
            "Mindbody": {
                "greenhouse_name": "mindbody",
                "logo": [
                    {
                        "url": "https://upload.wikimedia.org/wikipedia/commons/b/b2/Mindbody_logo.png",
                        "filename": "mindbody.png",
                    }
                ],
            },
            "Brooklyn Sports & Entertainment": {
                "greenhouse_name": "bseglobal",
                "logo": [
                    {
                        "url": "https://bkse.com/images/metadata/logo.jpg",
                        "filename": "bse.jpg",
                    }
                ],
            },
            "Gymshark": {
                "greenhouse_name": "gymshark",
                "logo": [
                    {
                        "url": "https://s101-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/019/210/original/Gymshark_Symbol_Logo_Black-01.jpg?1630003405",
                        "filename": "gymshark.jpg",
                    }
                ],
            },
            "Octagon": {
                "greenhouse_name": "octagon",
                "logo": [],
            },
            "Kambi": {
                "greenhouse_name": "kambi",
                "logo": [
                    {
                        "url": "https://s101-recruiting.cdn.greenhouse.io/external_greenhouse_job_boards/logos/400/043/510/original/Kambi_Logo_2023.png?1673968948",
                        "filename": "kambi.png",
                    }
                ],
            },
            "Eversports": {
                "greenhouse_name": "eversports",
                "logo": [
                    {
                        "url": "https://www.eversportsmanager.com/icon.svg",
                        "filename": "eversports.svg",
                    }
                ],
            },
        }

        for company, attributes in companies.items():

            response = requests.get(
                f"https://boards-api.greenhouse.io/v1/boards/{attributes['greenhouse_name']}/jobs?content=true"
            )

            if response.status_code != 200:
                print(f"Error in request for {company}")
                continue

            for job in response.json()["jobs"]:
                if not title_matches_keywords(job["title"], TECH_TITLE_KEYWORDS):
                    continue

                description = job["content"]
                # list_text = ""
                # for list_topics in job["lists"]:

                #     for k, v in list_topics.items():
                #         v = v.replace("<li>", "* ").replace("</li>", "  \n")
                #         list_text += v + "\n"

                # soup = BeautifulSoup(list_text, "html.parser")
                # soup_parsed = soup.get_text()
                decoded = html.unescape(description)

                full_description = markdownify.markdownify(decoded, heading_style="ATX")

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

                if (job["absolute_url"] in recent_urls) or (none_skill):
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
                createdAt = job["updated_at"]
                url = job["absolute_url"]
                location = job["location"]["name"]

                try:
                    country_info = find_country(location)
                    country = country_info["country"]
                    country_code = country_info["country_code"]
                except:
                    country = "united states"
                    country_code = "US"

                if (
                    ("remote" in location.lower())
                    | ("remote" in title.lower())
                    | ("remote" in full_description.lower())
                ):
                    accepts_remote = "Yes"
                else:
                    accepts_remote = "No"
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
                hours = "Fulltime"

                if re.search(
                    r"\b(?:part time|parttime)\b",
                    title + " " + description,
                    re.IGNORECASE,
                ):
                    hours = "Part time"

                if hours in [
                    "Full-time",
                ]:
                    hours = "Fulltime"

                if hours in ["Part-time", "Parttime"]:
                    hours = "Part time"

                if hours != "Part time" and hours != "Fulltime":
                    hours = "Fulltime"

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

                salary_data = job.get("pay_input_ranges", [])
                if len(salary_data) > 0:
                    salary = salary_data[0].get("max_cents", None)
                    try:
                        salary = int(salary) / 100
                    except:
                        salary = ""
                else:
                    salary = ""

                if not salary:
                    try:
                        salary = utils.extract_salary(full_description)[0]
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
