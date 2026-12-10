
# main.py

import argparse
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from collectors.news import fetch_news, remove_duplicates
from agent.classifier import classify_articles
from agent.deduplicator import deduplicate_similar_articles
from agent.selector import select_articles
from agent.summariser import send_to_agent
from email_service.formatter import build_html_email
from email_service.sender import send_email
from collectors.scores import get_scoreboards, select_scoreboard_matches, select_upcoming_matches


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

MAX_ARTICLES = 20
MAX_PER_SPORT = 4
MAX_PER_COMPETITION = 5

PREVIEW_FILE = BASE_DIR / "preview.html"

load_dotenv(BASE_DIR / ".env")

# Email sending is disabled unless explicitly enabled.
SEND_EMAIL_BY_DEFAULT = os.getenv(
    "SEND_EMAIL",
    "true"
).lower() == "true"


# --------------------------------------------------
# RSS FEEDS
# --------------------------------------------------

FEED_URLS = [

    # BASKETBALL

    {
        "url": "https://www.espn.com/espn/rss/nba/news",
        "sport": "Basketball",
        "competition": "NBA",
        "source": "ESPN",
    },
    {
        "url": "https://feeds.bbci.co.uk/sport/basketball/rss.xml",
        "sport": "Basketball",
        "competition": "International Basketball",
        "source": "BBC Sport",
    },
    {
        "url": "https://www.nytimes.com/athletic/rss/nba/",
        "sport": "Basketball",
        "competition": "NBA",
        "source": "The Athletic",
    },

    # SOCCER

    {
        "url": "https://www.skysports.com/rss/11095",
        "sport": "Soccer",
        "competition": "Football",
        "source": "Sky Sports",
    },
    {
        "url": "https://www.espn.com/espn/rss/soccer/news",
        "sport": "Soccer",
        "competition": "European Football",
        "source": "ESPN",
    },
    {
        "url": "https://feeds.bbci.co.uk/sport/football/rss.xml",
        "sport": "Soccer",
        "competition": "European Football",
        "source": "BBC Sport",
    },
    {
        "url": "https://feeds.bbci.co.uk/sport/football/premier-league/rss.xml",
        "sport": "Soccer",
        "competition": "Premier League",
        "source": "BBC Sport",
    },
    {
        "url": "https://feeds.bbci.co.uk/sport/football/champions-league/rss.xml",
        "sport": "Soccer",
        "competition": "Champions League",
        "source": "BBC Sport",
    },
    {
        "url": "https://feeds.bbci.co.uk/sport/football/european/rss.xml",
        "sport": "Soccer",
        "competition": "European Football",
        "source": "BBC Sport",
    },
    {
        "url": "https://www.nytimes.com/athletic/rss/football/",
        "sport": "Soccer",
        "competition": "European Football",
        "source": "The Athletic",
    },
    {
        "url": "https://www.nytimes.com/athletic/rss/premier-league/",
        "sport": "Soccer",
        "competition": "Premier League",
        "source": "The Athletic",
    },
    {
        "url": "https://www.skysports.com/rss/11661",
        "sport": "Soccer",
        "competition": "Premier League",
        "source": "Sky Sports",
    },

    # AMERICAN FOOTBALL

    {
        "url": "https://www.espn.com/espn/rss/nfl/news",
        "sport": "American Football",
        "competition": "NFL",
        "source": "ESPN",
    },
    {
        "url": "https://feeds.bbci.co.uk/sport/american-football/rss.xml",
        "sport": "American Football",
        "competition": "American Football",
        "source": "BBC Sport",
    },
    {
        "url": "https://www.nytimes.com/athletic/rss/nfl/",
        "sport": "American Football",
        "competition": "NFL",
        "source": "The Athletic",
    },
    {
        "url": "https://www.skysports.com/rss/12118",
        "sport": "American Football",
        "competition": "NFL",
        "source": "Sky Sports",
    },

    # COLLEGE FOOTBALL

    {
        "url": "https://www.espn.com/espn/rss/ncf/news",
        "sport": "College Football",
        "competition": "CFB",
        "source": "ESPN",
    },
    {
        "url": "https://www.nytimes.com/athletic/rss/college-football/",
        "sport": "College Football",
        "competition": "CFB",
        "source": "The Athletic",
    },

    # CRICKET

    {
        "url": "https://feeds.bbci.co.uk/sport/cricket/rss.xml",
        "sport": "Cricket",
        "competition": "International Cricket",
        "source": "BBC Sport",
    },
    {
        "url": "https://www.cricinfo.com/rss/content/story/feeds/0.xml",
        "sport": "Cricket",
        "competition": "International Cricket",
        "source": "ESPNcricinfo",
    },
    {
        "url": "https://www.skysports.com/rss/12123",
        "sport": "Cricket",
        "competition": "International Cricket",
        "source": "Sky Sports",
    },

    # BASEBALL

    {
        "url": "https://www.espn.com/espn/rss/mlb/news",
        "sport": "Baseball",
        "competition": "MLB",
        "source": "ESPN",
    },
]


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# NEWS COLLECTION
# --------------------------------------------------

def collect_all_articles():
    """Collect articles from all configured RSS feeds."""

    all_articles = []

    successful_feeds = 0
    failed_feeds = 0

    print("\nSPORTSDESK AI — NEWS COLLECTION")
    print("=" * 55)

    for feed in FEED_URLS:

        try:
            articles = fetch_news(
                feed["url"],
                feed["sport"],
                feed["competition"],
                feed["source"],
            )

            all_articles.extend(articles)
            successful_feeds += 1

            logger.info(
                "%s | %s: %s articles",
                feed["source"],
                feed["competition"],
                len(articles),
            )

        except Exception as error:

            failed_feeds += 1

            logger.warning(
                "Feed failed: %s | %s",
                feed["url"],
                error,
            )

    print("\nCOLLECTION SUMMARY")
    print("-" * 40)
    print(f"Configured feeds: {len(FEED_URLS)}")
    print(f"Successful feeds: {successful_feeds}")
    print(f"Failed feeds: {failed_feeds}")
    print(f"Total articles: {len(all_articles)}")

    return all_articles


# --------------------------------------------------
# ARTICLE PROCESSING
# --------------------------------------------------

def process_articles(all_articles):
    """
    Run the complete article processing pipeline.

    Order:
    1. Exact duplicate removal.
    2. Sport classification.
    3. Similar-story grouping.
    4. Article ranking and selection.
    """

    print("\nARTICLE PROCESSING")
    print("=" * 55)

    # Step 1: Remove exact duplicates.

    unique_articles = remove_duplicates(all_articles)

    print("\n1. EXACT DUPLICATE REMOVAL")
    print(f"Before: {len(all_articles)}")
    print(f"After:  {len(unique_articles)}")
    print(
        f"Removed: {len(all_articles) - len(unique_articles)}"
    )

    # Step 2: Classify articles.

    classified_articles = classify_articles(unique_articles)

    print("\n2. SPORT CLASSIFICATION")
    print(f"Accepted: {len(classified_articles)}")
    print(
        f"Rejected: {len(unique_articles) - len(classified_articles)}"
    )

    # Step 3: Group similar stories.

    grouped_articles = deduplicate_similar_articles(
        classified_articles,
        threshold=0.70,
    )

    print("\n3. SIMILAR-STORY GROUPING")
    print(f"Before grouping: {len(classified_articles)}")
    print(f"After grouping:  {len(grouped_articles)}")
    print(
        f"Stories combined: "
        f"{len(classified_articles) - len(grouped_articles)}"
    )

    # Step 4: Select the most important stories.

    selected_articles = select_articles(
        grouped_articles,
        max_total=MAX_ARTICLES,
        max_per_sport=MAX_PER_SPORT,
        max_per_competition=MAX_PER_COMPETITION,
    )

    print("\n4. ARTICLE SELECTION")
    print(f"Selected: {len(selected_articles)}")

    print("\nTOP SELECTED ARTICLES")
    print("-" * 55)

    for index, article in enumerate(
        selected_articles,
        start=1,
    ):

        score = article.get("priority_score", 0)
        source_count = article.get("source_count", 1)

        print(
            f"{index}. [{article.get('sport', 'Unknown')}] "
            f"{article.get('title', 'Untitled')}"
        )

        print(
            f"   Score: {score} | "
            f"Sources: {source_count}"
        )

    return selected_articles


# --------------------------------------------------
# NEWSLETTER GENERATION
# --------------------------------------------------

def generate_newsletter(selected_articles):
    briefing = send_to_agent(selected_articles)

    all_matches = get_scoreboards()

    live_results = select_scoreboard_matches(all_matches)
    upcoming_fixtures = select_upcoming_matches(all_matches)

    html_email = build_html_email(
        briefing,
        live_results,
        upcoming_fixtures,
    )

    PREVIEW_FILE.write_text(html_email, encoding="utf-8")

    return briefing, html_email


# --------------------------------------------------
# EMAIL DELIVERY
# --------------------------------------------------

def deliver_newsletter(html_email, send=False):
    """
    Send the newsletter only when explicitly enabled.

    Preview-only mode is the default.
    """

    if not send:

        print("\nPREVIEW-ONLY MODE")
        print("=" * 55)

        print("Email sending is disabled.")
        print(f"Preview available at: {PREVIEW_FILE.resolve()}")

        return False

    print("\nSENDING NEWSLETTER")
    print("=" * 55)

    send_email(html_email)

    print("Newsletter successfully submitted for delivery.")

    return True


# --------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------

def main(send=None):
    """Run the complete SportsDesk AI application."""

    if send is None:
        send = SEND_EMAIL_BY_DEFAULT

    print("\n")
    print("=" * 55)
    print("                 SPORTSDESK AI")
    print("             DAILY SPORTS BRIEFING")
    print("=" * 55)

    print(
        "Mode: "
        + ("EMAIL DELIVERY" if send else "PREVIEW ONLY")
    )

    try:

        # 1. Collect articles.

        all_articles = collect_all_articles()

        if not all_articles:
            raise RuntimeError(
                "No articles were collected. "
                "Check your RSS feeds and internet connection."
            )

        # 2. Process articles.

        selected_articles = process_articles(all_articles)

        if not selected_articles:
            raise RuntimeError(
                "No relevant articles passed classification "
                "and selection. Newsletter was not generated."
            )

        # 3. Generate newsletter.

        briefing, html_email = generate_newsletter(
            selected_articles
        )

        # 4. Deliver or save preview.

        email_sent = deliver_newsletter(
            html_email,
            send=send,
        )

        # 5. Final summary.

        print("\n" + "=" * 55)
        print("SPORTSDESK AI COMPLETED SUCCESSFULLY")
        print("=" * 55)

        print(f"Articles collected: {len(all_articles)}")
        print(f"Articles selected: {len(selected_articles)}")
        print(f"Email sent: {'Yes' if email_sent else 'No'}")
        print(f"Preview: {PREVIEW_FILE.resolve()}")

        return briefing

    except Exception:

        logger.exception(
            "SportsDesk AI pipeline failed."
        )

        raise


# --------------------------------------------------
# COMMAND-LINE ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="SportsDesk AI daily sports briefing"
    )

    parser.add_argument(
        "--send",
        action="store_true",
        help="Generate and send the newsletter email.",
    )

    args = parser.parse_args()

    # Sending requires either the --send flag or SEND_EMAIL=true.
    should_send = args.send or SEND_EMAIL_BY_DEFAULT

    main(send=should_send)
