
# collectors/news.py

import re
import requests
import feedparser

from html import unescape
from urllib.parse import urlsplit, urlunsplit


REQUEST_TIMEOUT = 20

HEADERS = {
    "User-Agent": (
        "SportsDeskAI/1.0 "
        "(sports news aggregator; RSS feed reader)"
    )
}


def clean_text(value):
    """Remove HTML tags and clean RSS text."""
    if not value:
        return ""

    value = unescape(str(value))
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def normalise_url(url):
    """Remove tracking parameters and fragments from article URLs."""
    if not url:
        return ""

    try:
        parts = urlsplit(str(url).strip())

        if parts.scheme not in ("http", "https") or not parts.netloc:
            return str(url).strip()

        # Remove common tracking parameters.
        tracking_parameters = (
            "utm_source",
            "utm_medium",
            "utm_campaign",
            "utm_term",
            "utm_content",
            "fbclid",
            "gclid",
        )

        query_parts = []

        for item in parts.query.split("&"):
            if not item:
                continue

            key = item.split("=", 1)[0].lower()

            if key not in tracking_parameters:
                query_parts.append(item)

        return urlunsplit((
            parts.scheme,
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            "&".join(query_parts),
            "",
        ))

    except (ValueError, TypeError):
        return str(url).strip()


def fetch_news(feed_url, sport, competition="Unknown", source="Unknown"):
    """
    Fetch and parse one RSS feed.

    Each article contains a consistent set of fields for the pipeline.
    """
    response = requests.get(
        feed_url,
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    feed = feedparser.parse(response.content)

    if feed.bozo and not feed.entries:
        raise ValueError(
            f"Could not parse RSS feed: {feed_url}"
        )

    articles = []

    for entry in feed.entries:
        title = clean_text(entry.get("title", ""))
        summary = clean_text(
            entry.get("summary")
            or entry.get("description")
            or ""
        )

        link = normalise_url(entry.get("link", ""))

        if not title or not link:
            continue

        published = (
            entry.get("published")
            or entry.get("updated")
            or ""
        )

        articles.append({
            "title": title,
            "link": link,
            "summary": summary,
            "sport": sport,
            "competition": competition,
            "source": source,
            "published": published,
        })

    return articles


def remove_duplicates(articles):
    """
    Remove exact duplicates using normalised URLs and headlines.

    Similar but non-identical headlines are handled separately by
    agent/deduplicator.py.
    """
    unique_articles = []
    seen_urls = set()
    seen_titles = set()

    for article in articles:
        url = normalise_url(
            article.get("link") or article.get("url") or ""
        )

        title = clean_text(article.get("title", "")).lower()
        title = re.sub(r"[^a-z0-9\s]", " ", title)
        title = re.sub(r"\s+", " ", title).strip()

        if url and url in seen_urls:
            continue

        if title and title in seen_titles:
            continue

        if url:
            seen_urls.add(url)

        if title:
            seen_titles.add(title)

        cleaned_article = article.copy()

        if url:
            cleaned_article["link"] = url

        unique_articles.append(cleaned_article)

    return unique_articles
