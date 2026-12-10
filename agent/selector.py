from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from collections import defaultdict
import re


IMPORTANT_KEYWORDS = {
    "breaking": 9,
    "confirmed": 7,
    "announces": 6,
    "announced": 6,
    "signs": 5,
    "signing": 5,
    "traded": 7,
    "trade": 5,
    "injury": 6,
    "injured": 6,
    "returns": 5,
    "return": 4,
    "retires": 7,
    "retirement": 7,
    "suspended": 6,
    "suspension": 6,
    "champion": 6,
    "championship": 6,
    "playoffs": 5,
    "playoff": 5,
    "record": 6,
    "historic": 6,
    "defeats": 4,
    "beats": 4,
    "wins": 3,
    "loses": 3,
    "victory": 3,
    "defeat": 3,
    "qualifies": 5,
    "eliminated": 5,
    "appointed": 5,
    "sacked": 6,
    "fired": 6,
    "resigns": 6,
    "mvp": 5,
    "all-star": 4,
    "world cup": 6,
    "super bowl": 7,
    "ashes": 5,
    "world series": 6,
}


# These are excluded from a news briefing, rather than merely
# receiving a lower score.
EXCLUDED_CONTENT = [
    "quiz",
    "quizzes",
    "power rankings",
    "rankings",
    "ranking",
    "mascot",
    "mock draft",
    "draft projection",
    "trade grades",
    "trade grade",
    "way-too-early",
    "way too early",
    "best bets",
    "betting odds",
    "mvp odds",
    "playoff odds",
    "predictions",
    "prediction",
    "retrospective",
    "look back",
    "looking back",
    "revisiting",
    "who deserved",
    "all-time ranking",
    "all time ranking",
    "top 25",
    "25 under 25",
    "top 10",
    "top 20",
    "newsletter",
]


# These are not automatically excluded, but receive a small penalty.
# Some analysis and previews are genuinely newsworthy.
LOW_PRIORITY_KEYWORDS = [
    "opinion",
    "column",
    "explainer",
    "what to know",
    "exploring possible",
    "early best bets",
]


SPORT_LIMITS = {
    "Basketball": 3,
    "Soccer": 3,
    "American Football": 3,
    "College Football": 2,
    "Cricket": 4,
    "Baseball": 2,
}

MINIMUM_ARTICLE_SCORE = 1


def parse_published_date(value):
    """Parse common RSS date formats into a timezone-aware datetime."""
    if not value:
        return None

    if isinstance(value, datetime):
        parsed = value
    else:
        value = str(value).strip()

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            try:
                parsed = parsedate_to_datetime(value)
            except (TypeError, ValueError, OverflowError):
                return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def get_article_date(article):
    """Support the date field names used by the project."""
    return (
        article.get("published")
        or article.get("published-date")
        or article.get("published_date")
        or article.get("date")
    )


def freshness_score(article, now=None):
    """Give newer stories a higher score."""
    if now is None:
        now = datetime.now(timezone.utc)

    published = parse_published_date(get_article_date(article))

    if published is None:
        return 0

    age_hours = (now - published).total_seconds() / 3600

    if age_hours < 0:
        return 0

    if age_hours <= 3:
        return 12
    if age_hours <= 12:
        return 10
    if age_hours <= 24:
        return 8
    if age_hours <= 48:
        return 5
    if age_hours <= 72:
        return 3
    if age_hours <= 96:
        return 1

    return 0


def article_text(article):
    """Combine headline and description for editorial checks."""
    title = str(article.get("title", ""))
    summary = str(article.get("summary", ""))
    return f"{title} {summary}".lower()


def is_low_value_article(article):
    """Identify content that should not appear in the briefing."""
    text = article_text(article)

    return any(
        phrase in text
        for phrase in EXCLUDED_CONTENT
    )


def keyword_score(article):
    """Score headlines for important developments."""
    title = str(article.get("title", "")).lower()
    score = 0

    for keyword, weight in IMPORTANT_KEYWORDS.items():
        if re.search(
            r"(?<![a-z0-9])" + re.escape(keyword) + r"(?![a-z0-9])",
            title,
        ):
            score += weight

    return min(score, 18)


def commentary_penalty(article):
    """Slightly lower the priority of commentary-style content."""
    text = article_text(article)

    for keyword in LOW_PRIORITY_KEYWORDS:
        if keyword in text:
            return 2

    return 0


def source_bonus(article):
    """Give a modest bonus when multiple sources cover a story."""
    source_count = article.get("source_count", 1)

    try:
        source_count = int(source_count)
    except (TypeError, ValueError):
        source_count = 1

    if source_count >= 4:
        return 4
    if source_count == 3:
        return 3
    if source_count == 2:
        return 2

    return 0


def score_article(article, now=None):
    """Calculate the overall article priority score."""
    return (
        freshness_score(article, now)
        + keyword_score(article)
        + source_bonus(article)
        - commentary_penalty(article)
    )


def competition_key(article):
    """Avoid treating every unknown competition as the same competition."""
    competition = (
        article.get("competition")
        or article.get("league")
    )

    if competition:
        return str(competition).strip().lower()

    sport = article.get("sport", "Unknown")
    return f"{sport}: unknown"



def select_articles(
    articles,
    max_total=15,
    max_per_sport=3,
    max_per_competition=4,
    max_articles=None,
    minimum_article_score=MINIMUM_ARTICLE_SCORE
):
    """
    Select a short, high-priority sports briefing.

    max_articles remains available for compatibility with older code.
    Sport-specific limits can be adjusted through SPORT_LIMITS.
    """
    if max_articles is not None:
        max_total = max_articles

    if not articles or max_total <= 0:
        print("No articles available for selection.")
        return []

    now = datetime.now(timezone.utc)

    ranked_articles = []
    low_value_excluded_count = 0
    low_score_excluded_count = 0

    for article in articles:

        # Exclude quizzes, predictions, rankings, etc.
        if is_low_value_article(article):
            low_value_excluded_count += 1
            continue

        scored_article = article.copy()
        scored_article["priority_score"] = score_article(
            article,
            now,
        )

        # Exclude articles below the minimum score.
        if scored_article["priority_score"] < minimum_article_score:
            low_score_excluded_count += 1
            continue

        ranked_articles.append(scored_article)

    ranked_articles.sort(
        key=lambda article: (
            article["priority_score"],
            freshness_score(article, now),
        ),
        reverse=True,
    )

    selected = []
    sport_counts = defaultdict(int)
    competition_counts = defaultdict(int)

    for article in ranked_articles:
        if len(selected) >= max_total:
            break

        sport = article.get("sport", "Unknown")
        competition = competition_key(article)

        sport_limit = SPORT_LIMITS.get(
            sport,
            max_per_sport,
        )

        if sport_counts[sport] >= sport_limit:
            continue

        if competition_counts[competition] >= max_per_competition:
            continue

        selected.append(article)
        sport_counts[sport] += 1
        competition_counts[competition] += 1

    print("\nSelection results:")
    print(f"Articles considered: {len(articles)}")
    print(f"Low-value articles excluded: {low_value_excluded_count}")
    print(f"Low-score articles excluded: {low_score_excluded_count}")
    print(f"Articles remaining after filtering: {len(ranked_articles)}")
    print(f"Articles selected: {len(selected)}")

    for sport, count in sorted(sport_counts.items()):
        print(f"{sport}: {count}")

    return selected
