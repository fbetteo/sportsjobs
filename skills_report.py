"""Build the SportsJobs skills statistics from past team and league postings.

Read-only against PostgreSQL. Not part of run_scripts.sh: run it by hand to
refresh the numbers, CSV, and charts behind the frontend's /statistics page.

    poetry run python skills_report.py [path/to/sportsjobs-frontend]

Postings are limited to soccer and the US major leagues (MLB, NBA, NFL, NHL),
reposts are removed, and each posting is checked for a fixed list of skills.
Sentences about AI in the hiring process ("AI is not used in our recruitment
process") are ignored so they do not count as an AI skill requirement.
"""

import csv
import json
import re
import sys
import textwrap
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv

from hetzner_utils import start_postgres_connection

DEFAULT_FRONTEND = Path(__file__).resolve().parent.parent / "sportsjobs-frontend"
SITE_URL = "sportsjobs.online/statistics"
# Coverage before mid-2025 was too thin to compare against.
TREND_START = pd.Timestamp("2025-07-01", tz="UTC")
MIN_POSTINGS = 50

SOCCER = "Soccer"
SOCCER_UK = "Soccer, UK employers"
US_LEAGUES = "US major leagues"
TEAMS_AND_LEAGUES = "Soccer + US major leagues"
US_LEAGUE_SPORTS = {"Baseball", "Basketball", "Football - NFL", "Hockey"}

SKILLS = {
    "Python": r"(?i:\bpython\b)",
    "SQL": r"(?i:\bsql\b)",
    "R": r"\bR\b(?!\s?[&/'])",
    "Tableau / Power BI": r"(?i:tableau|power ?bi\b)",
    "Machine learning": r"(?i:machine[- ]learning)|\bML\b",
    "AI": r"\bAI\b|\bLLMs?\b|(?i:artificial intelligence)",
    "Cloud (AWS, Azure, GCP)": r"\bAWS\b|(?i:\bazure\b|\bgcp\b|google cloud)",
    "Tracking data": r"(?i:tracking data)",
    "Video analysis": r"(?i:video analys|sportscode|nacsport)",
    "Computer vision": r"(?i:computer vision)",
}
SKILL_PATTERNS = {name: re.compile(pattern) for name, pattern in SKILLS.items()}

SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|\n+")
HIRING_WORDS = re.compile(r"recruit|interview|hiring|applica|candidate|resume|\bCV\b|see AI as a driver", re.I)

RED, BLUE = "#d7442b", "#4a6bc4"
INK, MUTED, GRID, SURFACE = "#1f1a17", "#6b625d", "#e6e2dc", "#fcfcfb"


def plain_text(description):
    # Markdown escapes ("R \&D") are removed, not spaced, so "R&D" stays one token.
    return re.sub(r"<[^>]+>", " ", (description or "").replace("\\", ""))


def without_hiring_ai_sentences(text):
    """Drop sentences about AI in the hiring process, keep everything else."""
    ai = SKILL_PATTERNS["AI"]
    return " ".join(
        sentence for sentence in SENTENCE_BREAK.split(text)
        if not (ai.search(sentence) and HIRING_WORDS.search(sentence))
    )


def skills_in(description):
    text = without_hiring_ai_sentences(plain_text(description))
    return {name: bool(pattern.search(text)) for name, pattern in SKILL_PATTERNS.items()}


def segment_of(sport):
    if sport == "Football - Soccer":
        return SOCCER
    if sport in US_LEAGUE_SPORTS:
        return US_LEAGUES
    return None


def half_year_start(timestamp):
    return pd.Timestamp(timestamp.year, 1 if timestamp.month <= 6 else 7, 1, tz="UTC")


def period_label(start, end):
    """'Jul–Dec 2025' for the half-year starting at start, cut at end (exclusive)."""
    last_month = min(start + pd.DateOffset(months=6), end) - pd.Timedelta(days=1)
    return f"{start:%b}–{last_month:%b %Y}"


def fetch_postings(conn):
    return pd.read_sql(
        "SELECT name AS title, company, country, sport_list, description, creation_date FROM jobs",
        conn,
    )


def clean_postings(raw, window_end):
    df = raw.copy()
    df["segment"] = df["sport_list"].map(segment_of)
    df = df[df["segment"].notna() & (df["creation_date"] < window_end)].copy()
    df["half"] = df["creation_date"].map(half_year_start)

    # Reposts: same company and title within a half-year -> keep the latest one.
    df["repost_key"] = df["company"].str.strip().str.lower() + "|" + df["title"].str.strip().str.lower()
    df = df.sort_values("creation_date").drop_duplicates(subset=["repost_key", "half"], keep="last")

    skills = pd.DataFrame([skills_in(d) for d in df["description"]], index=df.index)
    return pd.concat([df, skills], axis=1)


def share_row(cell, **labels):
    row = {**labels, "postings": len(cell), "employers": int(cell["company"].nunique())}
    for skill in SKILLS:
        row[skill] = round(cell[skill].mean() * 100, 1)
    return row


def trend_rows(df, window_end):
    rows = []
    recent = df[df["half"] >= TREND_START]
    for half, half_df in recent.groupby("half"):
        cells = [(TEAMS_AND_LEAGUES, half_df)] + list(half_df.groupby("segment"))
        for segment, cell in cells:
            if len(cell) >= MIN_POSTINGS:
                rows.append(share_row(cell, segment=segment, period=period_label(half, window_end)))
    return rows


def comparison_rows(df, window_start, window_end):
    """Skill shares over the last 12 months, one row per segment."""
    window = df[(df["creation_date"] >= window_start) & (df["creation_date"] < window_end)]
    window = window.drop_duplicates(subset="repost_key", keep="last")
    cells = [
        (SOCCER, window[window["segment"] == SOCCER]),
        (SOCCER_UK, window[(window["segment"] == SOCCER) & (window["country"] == "united kingdom")]),
        (US_LEAGUES, window[window["segment"] == US_LEAGUES]),
    ]
    period = period_label_span(window_start, window_end)
    return [share_row(cell, segment=segment, period=period) for segment, cell in cells if len(cell) >= MIN_POSTINGS]


def period_label_span(start, end):
    return f"{start:%b %Y}–{end - pd.Timedelta(days=1):%b %Y}"


def build_report(df, window_start, window_end):
    comparison = comparison_rows(df, window_start, window_end)
    return {
        "updatedAt": date.today().isoformat(),
        "period": period_label_span(window_start, window_end),
        "postings": sum(row["postings"] for row in comparison if row["segment"] != SOCCER_UK),
        "employers": int(df[(df["creation_date"] >= window_start)]["company"].nunique()),
        "skills": list(SKILLS),
        "trend": trend_rows(df, window_end),
        "comparison": comparison,
    }


def write_csv(report, path):
    # utf-8-sig so Excel shows the dashes in period names correctly.
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["table", "segment", "period", "postings", "employers", "skill", "share_of_postings_pct"])
        for table in ("trend", "comparison"):
            for row in report[table]:
                for skill in SKILLS:
                    writer.writerow([table, row["segment"], row["period"], row["postings"], row["employers"], skill, row[skill]])


def chart_frame(title, subtitle, source, logo_path, size=(10, 6.2)):
    fig = plt.figure(figsize=size, dpi=200, facecolor=SURFACE)
    fig.text(0.04, 0.95, title, fontsize=17, fontweight="bold", color=INK, va="top")
    fig.text(0.04, 0.885, subtitle, fontsize=11, color=MUTED, va="top")
    fig.text(0.04, 0.025, textwrap.fill(source, 115), fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    logo = plt.imread(logo_path)
    logo_ax = fig.add_axes([0.80, 0.005, 0.17, 0.085])
    logo_ax.imshow(logo)
    logo_ax.axis("off")
    return fig


def style_axes(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)


def ai_trend_chart(report, logo_path, path):
    rows = [row for row in report["trend"] if row["segment"] == TEAMS_AND_LEAGUES]
    periods = [row["period"] for row in rows]
    total = sum(row["postings"] for row in rows)
    fig = chart_frame(
        "Sports data job ads mentioning AI have quadrupled",
        "Share of data and analytics postings at soccer clubs and US major-league teams that mention\n"
        "AI or machine learning. Machine learning has held steady.",
        f"Source: SportsJobs Online, {total:,} postings, {periods[0]} to {periods[-1]}. "
        f"Hiring-process mentions of AI excluded. {SITE_URL}",
        logo_path,
    )
    ax = fig.add_axes([0.07, 0.17, 0.72, 0.62])
    style_axes(ax)
    x = range(len(periods))
    for skill, color in (("AI", RED), ("Machine learning", BLUE)):
        values = [row[skill] for row in rows]
        ax.plot(x, values, color=color, linewidth=2.5, marker="o", markersize=8, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.annotate(f"{skill}  {values[-1]:.0f}%", (x[-1], values[-1]), xytext=(12, 0), textcoords="offset points",
                    va="center", fontsize=11, fontweight="bold", color=INK, annotation_clip=False)
        ax.annotate(f"{values[0]:.0f}%", (x[0], values[0]), xytext=(-12, 0), textcoords="offset points",
                    va="center", ha="right", fontsize=10, color=INK, annotation_clip=False)
    ax.set_xticks(list(x), periods)
    ax.set_xlim(-0.35, len(periods) - 1 + 0.15)
    ax.set_ylim(0, max(max(r["AI"], r["Machine learning"]) for r in rows) * 1.25)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)


def skills_comparison_chart(report, logo_path, path):
    rows = {row["segment"]: row for row in report["comparison"]}
    soccer, us = rows[SOCCER], rows[US_LEAGUES]
    skills = sorted(SKILLS, key=lambda s: soccer[s])
    fig = chart_frame(
        "Soccer clubs want dashboards and video. US leagues don't.",
        f"Share of data and analytics postings that mention each skill, {report['period']}",
        f"Source: SportsJobs Online, {soccer['postings']:,} soccer postings ({soccer['employers']} employers) and "
        f"{us['postings']:,} MLB/NBA/NFL/NHL postings ({us['employers']} employers). {SITE_URL}",
        logo_path,
        size=(10, 7.4),
    )
    ax = fig.add_axes([0.24, 0.15, 0.70, 0.66])
    style_axes(ax)
    height = 0.38
    y = range(len(skills))
    for offset, row, color, label in ((height / 2 + 0.02, soccer, RED, SOCCER), (-height / 2 - 0.02, us, BLUE, US_LEAGUES)):
        values = [row[s] for s in skills]
        ax.barh([i + offset for i in y], values, height=height, color=color, label=label)
        for i, value in zip(y, values):
            ax.text(value + 0.6, i + offset, f"{value:.0f}%", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(list(y), skills)
    ax.tick_params(axis="y", labelsize=10.5, labelcolor=INK)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False, fontsize=10.5, labelcolor=INK)
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)


def to_typescript(report):
    return (
        "// Generated by skills_report.py in the scraper repo. Do not edit by hand;\n"
        "// re-run that script to refresh the numbers.\n\n"
        f"export const skillsReport = {json.dumps(report, indent=4, ensure_ascii=False)} as const;\n"
    )


def main():
    frontend = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FRONTEND
    stats_dir = frontend / "public" / "statistics"
    stats_dir.mkdir(parents=True, exist_ok=True)

    window_end = pd.Timestamp(date.today().replace(day=1), tz="UTC")
    window_start = window_end - pd.DateOffset(months=12)

    load_dotenv()
    conn = start_postgres_connection()
    try:
        raw = fetch_postings(conn)
    finally:
        conn.close()

    df = clean_postings(raw, window_end)
    report = build_report(df, window_start, window_end)

    for table in ("trend", "comparison"):
        print(f"\n{table}:")
        print(pd.DataFrame(report[table]).to_string(index=False))

    logo = frontend / "public" / "sportsjobs_logo_color_rectangular_202606.png"
    write_csv(report, stats_dir / "sports-data-skills.csv")
    ai_trend_chart(report, logo, stats_dir / "ai-vs-machine-learning-sports-jobs.png")
    skills_comparison_chart(report, logo, stats_dir / "soccer-vs-us-leagues-skills.png")
    (frontend / "lib" / "skillsReportData.ts").write_text(to_typescript(report), encoding="utf-8")
    print(f"\nWrote CSV, charts, and data file under {frontend}")


if __name__ == "__main__":
    main()
