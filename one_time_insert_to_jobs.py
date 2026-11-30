## Use this conversation to paste the job description and get a structured record for the job posting.
# old from o3 (failed last time) https://chatgpt.com/c/6833c16d-cd28-8004-8216-f4ce7dfa60e4
# gpt5: https://chatgpt.com/c/68a477c4-bb38-8330-b613-83e6d3347c73


# Forward the DB connection from the hetzner server to your local machine
# ssh -L 5432:localhost:5432 root@188.245.110.228

# Steps
# - Replace the description_raw with the actual job description
# - Paste the record returned by chatGPT into the `record` variable
# - Update the URL to the job posting
# - Update the logo URL
# - Run everything


import re
from datetime import datetime
from markdownify import markdownify as md


def to_markdown(text):
    """Turn a pasted description (HTML, or Word/plain text with optional ### headings) into markdown."""
    text = text.strip()
    if re.search(r"<(p|div|br|li|ul|ol|h[1-6])\b", text, re.IGNORECASE):
        return md(text, heading_style="ATX")

    # Word / plain text: every line is its own paragraph, "•" bullets become list items.
    output = ""
    previous_is_bullet = False
    for line in text.splitlines():
        line = re.sub(r"^([•·▪◦]|[-*](?=\s))\s*", "- ", line.strip())
        line = re.sub(r"^(#{1,6})(?=[^#\s])", r"\1 ", line)  # "###Title" -> "### Title"
        if not line:
            continue
        is_bullet = line.startswith("- ")
        if output:
            output += "\n" if (is_bullet and previous_is_bullet) else "\n\n"
        output += line
        previous_is_bullet = is_bullet
    return output


description_raw = """


XEF Labs is a UK-based sports technology startup focused on improving how performance nutrition is delivered and executed in elite sport. Founded by professionals with extensive experience working alongside elite athletes, we are developing technology to help bridge the gap between nutrition planning and everyday execution.

As we grow our network across professional sport, we are looking for credible, well-connected individuals who can introduce us to the right people and help develop lasting commercial relationships.

### The opportunity

This is a flexible, remote, 100% commission-based opportunity for people who already have genuine relationships within professional sport. We are not seeking high-volume cold calling. We value trusted introductions, industry knowledge and the ability to open meaningful conversations.

### Sports we want to reach

Football and academies  •  Basketball  •  Cycling  •  Tennis  •  Rugby  •  Cricket  •  Motorsport  •  Olympic sports, federations and high-performance programmes  •  Other professional clubs and academies

### What you will do

    • Identify and introduce XEF Labs to relevant decision-makers in your sporting network.
    • Facilitate introductions to heads of performance, nutritionists, academy directors, sporting directors and club executives.
    • Help develop partnerships and commercial opportunities with clubs, academies and sporting organisations.
    • Support discussions and relationship development where appropriate, working directly with the founders.

### Who we are looking for

You may have experience in sports management, athlete representation, professional clubs, academies, federations, sports consultancy, performance services, commercial partnerships or business development. Formal sales experience is not essential; trusted access to relevant people is.

### What we offer

    • Attractive, uncapped commission on successful commercial agreements.
    • Flexible, remote engagement alongside existing professional commitments.
    • Direct access to the founders of an early-stage sports technology business.
    • Potential to build a longer-term strategic relationship as the company grows.

Remuneration: Commission only; no fixed salary or guaranteed income. Commission terms and qualifying deals will be agreed in writing before any introductions are made.
Engagement: Independent contractor / commercial partnership, subject to a written agreement.

### How to apply

Send your LinkedIn profile or CV and a short introduction explaining the sport(s) you know best, the types of clubs or organisations in your network, and the decision-makers you are well placed to introduce.

Contact: support@xef-labs.com  |  www.xef-labs.com
"""
# Accepts HTML (converted with markdownify) or Word/plain text (add "### " before headings yourself).
full_description = to_markdown(description_raw)

record = {
    "name": "Sports Business Development & Partnerships Consultant",
    "status": "Open",
    "start_date": datetime.utcnow().date().isoformat(),
    "url": "",
    "location": "Worldwide",
    "country": None,
    "country_code": None,
    "seniority": "With Experience",
    "description": full_description,
    "sport_list": None,
    "skills": ["Sports", "Networks", "Manager"],
    "job_area": None,  # Business development is outside the available categories
    "remote": True,
    "remote_office": "Global Remote",
    "salary": "Commission only (uncapped)",
    "language": ["English"],
    "company": "XEF Labs",
    "industry": "Sports",
    "job_type": "Temporary",  # Independent contractor; closest available category
    "hours": "Part time",
    "logo_permanent_url": "https://media.licdn.com/dms/image/v2/D4E0BAQGBLx7pNVbjZg/company-logo_200_200/B4EaCqIBmDHMAE-/0/1789560625822?e=2147483647&v=beta&t=NWXU4lUoLtm4AwCmO-RvJsnr-b_eEMFhn91qPACFRGY",
    "post_duration": 30,
    "post_tier": "Free",
    "featured": "0 - top",
    "creation_date": datetime.utcnow().isoformat(),
}


from hetzner_utils import (
    start_postgres_connection,
    get_recent_urls,
    get_skills,
    insert_records,
)

conn = start_postgres_connection()
with conn as conn:
    insert_records(conn, "jobs", record)
