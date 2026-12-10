
# email_service/formatter.py

import os
import re
import html
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import markdown
import bleach
from dotenv import load_dotenv


load_dotenv()

TIMEZONE = os.getenv("NEWSLETTER_TIMEZONE", "Europe/Istanbul")

SPORT_EMOJIS = {
    "Basketball": "🏀",
    "Soccer": "⚽",
    "American Football": "🏈",
    "College Football": "🎓",
    "Cricket": "🏏",
    "Baseball": "⚾",
    "Key Takeaways": "📌",
    "Scores & Results": "🏆",
    "Today's Headline": "🔥",
}

ALLOWED_TAGS = [
    "h1", "h2", "h3", "h4",
    "p", "br", "hr",
    "strong", "b", "em", "i",
    "ul", "ol", "li",
    "a", "blockquote",
    "code", "pre",
]

ALLOWED_ATTRIBUTES = {
    "a": ["href", "title"],
}


def get_publication_date():
    """Return the current date in the configured timezone."""
    try:
        timezone = ZoneInfo(TIMEZONE)
    except (ZoneInfoNotFoundError, ValueError):
        timezone = ZoneInfo("UTC")

    return datetime.now(timezone).strftime("%A, %d %B %Y")


def add_section_emojis(content):
    """Add consistent emojis to recognised section headings."""

    for section, emoji in SPORT_EMOJIS.items():
        escaped_section = re.escape(section)

        content = re.sub(
            rf"(<h2>){escaped_section}(</h2>)",
            rf"\1{emoji} {section}\2",
            content,
            flags=re.IGNORECASE,
        )

    return content


def convert_markdown_to_html(briefing):
    """Convert Markdown into sanitised HTML."""

    raw_html = markdown.markdown(
        briefing,
        extensions=["extra", "sane_lists"],
        output_format="html5",
    )

    clean_html = bleach.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=["http", "https", "mailto"],
        strip=True,
    )

    return add_section_emojis(clean_html)


def format_match_time(date_string):
    """Convert an ESPN event date into the newsletter's local time."""
    try:
        timezone = ZoneInfo(TIMEZONE)
        event_date = datetime.fromisoformat(
            date_string.replace("Z", "+00:00")
        )

        if event_date.tzinfo is None:
            event_date = event_date.replace(tzinfo=ZoneInfo("UTC"))

        return event_date.astimezone(timezone).strftime(
            "%a %d %b, %I:%M %p"
        )

    except (AttributeError, ValueError, ZoneInfoNotFoundError):
        return ""



def format_match(match):
    """Render a polished, email-compatible match card."""

    sport = match.get("sport", "Sport")
    status = match.get("status", "")
    competition = match.get("competition", "")
    teams = match.get("teams", [])

    emojis = {
        "Basketball": "🏀",
        "Soccer": "⚽",
        "American Football": "🏈",
        "College Football": "🎓",
        "Cricket": "🏏",
        "Baseball": "⚾",
    }

    status_styles = {
        "Live": ("LIVE", "#FCE8E8", "#B42318"),
        "Completed": ("FULL TIME", "#E8EEF7", "#344B6C"),
        "Scheduled": ("UPCOMING", "#FFF2D6", "#946200"),
    }

    status_label, status_bg, status_color = status_styles.get(
        status,
        (status.upper(), "#EEF1F5", "#526078")
    )

    competition_html = html.escape(str(competition))
    sport_name = html.escape(str(sport))
    emoji = emojis.get(sport, "🏅")

    team_rows = []

    for team in teams:
        name = html.escape(str(team.get("team", "Unknown")))
        score = team.get("score")

        score_html = ""

        if score is not None:
            score_html = (
                f'<td align="right" style="'
                f'font-size:21px;font-weight:800;'
                f'color:#111D32;padding:8px 0 8px 12px;'
                f'white-space:nowrap;">'
                f'{html.escape(str(score))}</td>'
            )

        team_rows.append(f"""
            <tr>
                <td style="
                    padding:8px 0;
                    font-size:14px;
                    font-weight:700;
                    color:#172338;
                ">
                    {name}
                </td>
                {score_html}
            </tr>
        """)

    teams_html = "".join(team_rows)

    event_time = ""

    if status == "Scheduled":
        formatted_time = format_match_time(match.get("date"))

        if formatted_time:
            event_time = f"""
                <tr>
                    <td colspan="2" style="
                        padding-top:10px;
                        color:#66758A;
                        font-size:11px;
                    ">
                        🕒 {html.escape(formatted_time)}
                    </td>
                </tr>
            """

    source_html = ""
    source_url = match.get("url")

    if source_url and str(source_url).startswith("https://"):
        safe_url = html.escape(str(source_url), quote=True)
        source_html = f"""
            <a href="{safe_url}" style="
                color:#1769AA;
                font-size:11px;
                font-weight:bold;
                text-decoration:none;
            ">VIEW MATCH ↗</a>
        """

    return f"""
    <table role="presentation" width="100%"
           cellspacing="0" cellpadding="0" border="0"
           style="
               margin:0 0 12px 0;
               background-color:#F5F7FA;
               border:1px solid #E5EAF1;
               border-collapse:separate;
               border-spacing:0;
           ">
        <tr>
            <td style="padding:13px 15px 5px 15px;">
                <table role="presentation" width="100%"
                       cellspacing="0" cellpadding="0">
                    <tr>
                        <td style="
                            color:#66758A;
                            font-size:10px;
                            font-weight:bold;
                            letter-spacing:1px;
                        ">
                            {emoji} {sport_name.upper()}
                        </td>
                        <td align="right">
                            <span style="
                                display:inline-block;
                                background-color:{status_bg};
                                color:{status_color};
                                padding:5px 8px;
                                font-size:9px;
                                font-weight:bold;
                                letter-spacing:0.7px;
                            ">
                                {status_label}
                            </span>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>

        <tr>
            <td style="padding:2px 15px 13px 15px;">
                <div style="
                    color:#8A94A6;
                    font-size:11px;
                    margin-bottom:5px;
                ">
                    {competition_html}
                </div>

                <table role="presentation" width="100%"
                       cellspacing="0" cellpadding="0">
                    {teams_html}
                    {event_time}
                </table>

                <div style="margin-top:9px;">
                    {source_html}
                </div>
            </td>
        </tr>
    </table>
    """


def build_score_section(matches, heading, empty_message):
    """Render a scoreboard section grouped by sport."""

    if not matches:
        return f"""
        <table role="presentation" width="100%"
               cellspacing="0" cellpadding="0"
               style="margin-bottom:20px;">
            <tr>
                <td style="
                    padding:16px;
                    background-color:#F5F7FA;
                    color:#66758A;
                    font-size:13px;
                ">
                    {html.escape(empty_message)}
                </td>
            </tr>
        </table>
        """

    grouped = {}

    for match in matches:
        sport = match.get("sport", "Other")
        grouped.setdefault(sport, []).append(match)

    sections = []

    for sport, sport_matches in grouped.items():
        emoji = {
            "Basketball": "🏀",
            "Soccer": "⚽",
            "American Football": "🏈",
            "College Football": "🎓",
            "Cricket": "🏏",
            "Baseball": "⚾",
        }.get(sport, "🏅")

        sections.append(f"""
            <tr>
                <td style="
                    padding:17px 0 8px 0;
                    color:#172338;
                    font-size:13px;
                    font-weight:800;
                    letter-spacing:1px;
                ">
                    {emoji} {html.escape(str(sport)).upper()}
                </td>
            </tr>
        """)

        for match in sport_matches:
            sections.append(f"""
                <tr>
                    <td>
                        {format_match(match)}
                    </td>
                </tr>
            """)

    return f"""
        <table role="presentation" width="100%"
               cellspacing="0" cellpadding="0" border="0">
            <tr>
                <td style="
                    padding:0 0 5px 0;
                    color:#66758A;
                    font-size:11px;
                    font-weight:bold;
                    letter-spacing:1px;
                ">
                    {len(matches)} MATCHES
                </td>
            </tr>
            {''.join(sections)}
        </table>
    """


def build_score_sections(live_results=None, upcoming_fixtures=None):
    """Build the complete match-centre section."""

    live_results = live_results or []
    upcoming_fixtures = upcoming_fixtures or []

    live_html = build_score_section(
        live_results,
        "LIVE & RESULTS",
        "No live matches or recent results available."
    )

    upcoming_html = build_score_section(
        upcoming_fixtures,
        "UPCOMING FIXTURES",
        "No upcoming fixtures available."
    )

    return f"""
        <table role="presentation" width="100%"
               cellspacing="0" cellpadding="0" border="0"
               style="margin-bottom:25px;">
            <tr>
                <td style="
                    padding:18px 20px;
                    background-color:#111D32;
                    border-top:4px solid #F2B632;
                ">
                    <div style="
                        color:#F2B632;
                        font-size:10px;
                        font-weight:bold;
                        letter-spacing:2px;
                    ">
                        SPORTSDESK AI · MATCH CENTRE
                    </div>
                    <div style="
                        color:#FFFFFF;
                        font-size:25px;
                        font-weight:800;
                        margin-top:5px;
                    ">
                        The Scoreboard
                    </div>
                    <div style="
                        color:#C4CEDE;
                        font-size:11px;
                        margin-top:5px;
                    ">
                        LIVE ACTION · RESULTS · UPCOMING GAMES
                    </div>
                </td>
            </tr>
            <tr>
                <td style="padding-top:12px;">
                    {live_html}
                    <div style="
                        border-top:1px solid #E5EAF1;
                        margin:12px 0;
                    "></div>
                    {upcoming_html}
                </td>
            </tr>
        </table>
    """



def build_html_email(
    briefing,
    live_results=None,
    upcoming_fixtures=None
):

    """Build the complete SportsDesk AI newsletter."""

    if not briefing or not str(briefing).strip():
        raise ValueError("The newsletter briefing cannot be empty.")

    publication_date = html.escape(get_publication_date())
    content_html = convert_markdown_to_html(str(briefing))
    score_html = build_score_sections(
    live_results,
    upcoming_fixtures
)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="x-apple-disable-message-reformatting">
    <title>SportsDesk AI | Daily Briefing</title>

    <style>
        @media only screen and (max-width: 600px) {{
            .outer-padding {{
                padding: 12px 5px !important;
            }}

            .masthead {{
                padding: 25px 22px !important;
            }}

            .main-content {{
                padding: 23px 19px !important;
            }}

            .footer {{
                padding: 20px !important;
            }}

            .brand-title {{
                font-size: 29px !important;
            }}
        }}
    </style>
</head>

<body style="
    margin: 0;
    padding: 0;
    background-color: #edf0f4;
    font-family: Arial, Helvetica, sans-serif;
    color: #202b3c;
">

<table role="presentation" width="100%" cellspacing="0" cellpadding="0"
       border="0" style="background-color: #edf0f4;">
<tr>
<td align="center" class="outer-padding" style="padding: 30px 12px;">

<table role="presentation" width="100%" cellspacing="0" cellpadding="0"
       border="0" style="
           max-width: 700px;
           background-color: #ffffff;
           border-collapse: collapse;
       ">

    <!-- TOP ACCENT -->
    <tr>
        <td height="5" style="
            height: 5px;
            background-color: #f2a900;
            font-size: 0;
            line-height: 0;
        ">&nbsp;</td>
    </tr>

    <!-- MASTHEAD -->
    <tr>
        <td class="masthead" style="
            background-color: #111d32;
            padding: 34px 38px 29px 38px;
        ">

            <p style="
                margin: 0 0 12px 0;
                color: #f2b632;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 2.5px;
            ">
                THE DAILY SPORTS BRIEFING
            </p>

            <h1 class="brand-title" style="
                margin: 0;
                color: #ffffff;
                font-size: 36px;
                line-height: 1.15;
                font-weight: 800;
                letter-spacing: -1px;
            ">
                SportsDesk <span style="color: #f2b632;">AI</span>
            </h1>

            <p style="
                margin: 12px 0 0 0;
                color: #d0d8e5;
                font-size: 14px;
                line-height: 1.5;
            ">
                The stories. The results. The bigger picture.
            </p>

            <table role="presentation" cellspacing="0" cellpadding="0"
                   border="0" style="margin-top: 22px;">
                <tr>
                    <td style="
                        padding: 8px 12px;
                        border: 1px solid #526078;
                        color: #ffffff;
                        font-size: 12px;
                    ">
                        {publication_date}
                    </td>
                </tr>
            </table>

        </td>
    </tr>

    <!-- EDITORIAL STRIP -->
    <tr>
        <td style="
            padding: 13px 38px;
            background-color: #f2a900;
            color: #172338;
            font-size: 11px;
            font-weight: bold;
            letter-spacing: 1.4px;
        ">
            YOUR DAILY ROUND-UP
        </td>
    </tr>

    <!-- MAIN CONTENT -->
    <tr>
        <td class="main-content" style="
            padding: 31px 38px 38px 38px;
            font-size: 15px;
            line-height: 1.65;
            color: #39465a;
            overflow-wrap: anywhere;
            word-wrap: break-word;
        ">

            <style>
                h1 {{
                    color: #111d32;
                }}

                h2 {{
                    margin: 36px 0 18px 0;
                    padding: 0 0 12px 0;
                    border-bottom: 2px solid #e6eaf0;
                    color: #111d32;
                    font-size: 21px;
                    line-height: 1.35;
                    font-weight: 800;
                }}

                h2:first-child {{
                    margin-top: 0;
                }}

                h3 {{
                    margin: 27px 0 8px 0;
                    color: #172b4d;
                    font-size: 17px;
                    line-height: 1.4;
                    font-weight: 750;
                }}

                h3 + p {{
                    margin-top: 7px;
                }}

                p {{
                    margin: 9px 0 14px 0;
                }}

                a {{
                    color: #1769aa;
                    font-weight: bold;
                    text-decoration: underline;
                    overflow-wrap: anywhere;
                }}

                strong, b {{
                    color: #172b4d;
                }}

                ul, ol {{
                    padding-left: 22px;
                    margin: 12px 0 18px 0;
                }}

                li {{
                    margin-bottom: 9px;
                    padding-left: 3px;
                }}

                blockquote {{
                    margin: 17px 0;
                    padding: 12px 17px;
                    border-left: 4px solid #f2a900;
                    background-color: #f5f7fa;
                    color: #475467;
                }}

                hr {{
                    border: 0;
                    border-top: 1px solid #e6eaf0;
                    margin: 25px 0;
                }}

                code {{
                    background-color: #f1f4f8;
                    padding: 2px 5px;
                    border-radius: 3px;
                }}
            </style>

                        {score_html}

            <hr style="
                border: 0;
                border-top: 1px solid #e6eaf0;
                margin: 30px 0;
            ">

            {content_html}

        </td>
    </tr>

    <!-- FOOTER -->
    <tr>
        <td class="footer" style="
            padding: 24px 38px;
            background-color: #111d32;
            color: #c4cede;
            font-size: 12px;
            line-height: 1.7;
        ">

            <p style="
                margin: 0 0 7px 0;
                color: #ffffff;
                font-size: 15px;
                font-weight: bold;
            ">
                SportsDesk AI
            </p>

            <p style="margin: 0; color: #c4cede;">
                The stories. The results. The bigger picture.
            </p>

            <hr style="
                border: 0;
                border-top: 1px solid #354258;
                margin: 17px 0;
            ">

            <p style="
                margin: 0;
                color: #aab6c8;
                font-size: 11px;
            ">
                AI-generated briefing. Original reporting is available
                through the linked source articles.
            </p>

        </td>
    </tr>

</table>

</td>
</tr>
</table>

</body>
</html>
"""


def format_email(
    briefing,
    live_results=None,
    upcoming_fixtures=None
):
    """Backwards-compatible alias."""
    return build_html_email(
        briefing,
        live_results,
        upcoming_fixtures
    )
