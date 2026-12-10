
import re
from difflib import SequenceMatcher


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but",
    "by", "for", "from", "has", "have", "he", "her", "his",
    "in", "into", "is", "it", "its", "of", "on", "or", "that",
    "the", "their", "there", "they", "this", "to", "was", "were",
    "will", "with", "out", "due",
}


def normalise_title(title):
    """Return a consistent, comparable version of a headline."""
    if not title:
        return ""

    title = str(title).lower()
    title = title.replace("season-ending", "season ending")
    title = re.sub(r"[^a-z0-9\s]", " ", title)
    title = re.sub(r"\s+", " ", title).strip()

    return title


def title_tokens(title):
    """Return meaningful headline words, excluding common stop words."""
    normalised = normalise_title(title)

    return {
        word
        for word in normalised.split()
        if word not in STOP_WORDS and len(word) > 1
    }


def are_similar_articles(article_a, article_b):
    """Check whether two headlines describe the same story."""

    sport_a = article_a.get("sport", "Unknown")
    sport_b = article_b.get("sport", "Unknown")

    # Never combine stories from different sports.
    if sport_a != sport_b:
        return False

    title_a = normalise_title(article_a.get("title", ""))
    title_b = normalise_title(article_b.get("title", ""))

    if not title_a or not title_b:
        return False

    if title_a == title_b:
        return True

    tokens_a = title_tokens(title_a)
    tokens_b = title_tokens(title_b)

    if not tokens_a or not tokens_b:
        return False

    shared_tokens = tokens_a.intersection(tokens_b)

    # Require several meaningful words in common. This prevents
    # generic headlines from being grouped too easily.
    if len(shared_tokens) < 3:
        return False

    overlap = len(shared_tokens) / min(len(tokens_a), len(tokens_b))

    if overlap >= 0.80:
        return True

    # A secondary check catches very small wording differences.
    sequence_similarity = SequenceMatcher(
        None,
        title_a,
        title_b
    ).ratio()

    return sequence_similarity >= 0.90


def get_article_sources(article):
    """Extract source records from an article, including its own URL."""
    sources = []

    existing_sources = article.get("sources", [])

    if isinstance(existing_sources, list):
        for source in existing_sources:
            if isinstance(source, dict):
                sources.append(source.copy())

    link = article.get("link") or article.get("url")

    if link:
        sources.append({
            "url": link,
            "source": article.get("source", "Unknown"),
            "title": article.get("title", ""),
        })

    return sources


def merge_article_group(articles):
    """Merge a group of articles while preserving their source URLs."""
    if not articles:
        return {}

    # Keep the first article as the primary article.
    merged = articles[0].copy()

    sources = []
    seen_urls = set()

    for article in articles:
        for source in get_article_sources(article):
            url = source.get("url")

            if not url or url in seen_urls:
                continue

            seen_urls.add(url)
            sources.append(source)

    merged["sources"] = sources
    merged["source_count"] = len(sources)

    return merged


def deduplicate_similar_articles(articles, threshold=0.70):
    """
    Group exact and sufficiently similar headlines.

    Articles are only compared when they belong to the same sport.
    All distinct source URLs are retained in the merged article.
    """
    if not articles:
        return []

    groups = []
    used_indices = set()

    for index, article in enumerate(articles):
        if index in used_indices:
            continue

        group = [article]
        used_indices.add(index)

        # Compare against all later articles. This also allows a
        # group to collect several reports about the same story.
        for other_index in range(index + 1, len(articles)):
            if other_index in used_indices:
                continue

            candidate = articles[other_index]

            if any(
                are_similar_articles(candidate, grouped_article)
                for grouped_article in group
            ):
                group.append(candidate)
                used_indices.add(other_index)

        groups.append(merge_article_group(group))

    return groups
