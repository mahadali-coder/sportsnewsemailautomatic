
# agent/summariser.py

import json
import os
from collections import defaultdict

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise RuntimeError(
        "OPENAI_API_KEY is missing. Add it to your .env file."
    )

client = OpenAI(api_key=api_key)


SYSTEM_PROMPT = """
You are the editorial summarisation engine for SportsDesk AI.

You must return valid JSON only. Do not include Markdown fences
or any text outside the JSON object.

Your task is to produce a concise, accurate daily sports briefing.

STRICT RULES:

1. Use only information contained in the supplied articles.
2. Never invent scores, statistics, injuries, quotes, dates,
   transfers, results, player names or other details.
3. If an article does not provide enough information, keep the
   summary general rather than guessing.
4. Do not combine separate events into one story.
5. Do not introduce information from your own background knowledge.
6. Do not turn speculation into confirmed news.
7. Distinguish reported information from officially confirmed
   information.
8. Do not create, modify or guess source URLs.
9. Do not include unrelated sports.
10. Do not describe an athlete's position, role or identity unless
    the supplied article supports it.
11. Avoid repetitive wording and unnecessary commentary.
12. Prioritise concrete news over opinion, predictions and rankings.
13. Keep summaries concise, informative and readable.
14. For the score field:
    - Include an exact match score only when it appears in the
      supplied article information.
    - Include the teams and competition when available.
    - Use null if no score or result is explicitly provided.
    - Never calculate, infer or invent a score.

For every supplied article, return:
- its exact article ID;
- a concise, accurate headline;
- a factual summary of approximately two sentences;
- a score field containing the exact reported score/result,
  or null if no score is provided.

Do not add a "why it matters" section or significance field.

Return valid JSON only, using this structure:

{
    "stories": [
        {
            "id": "A1",
            "headline": "A concise headline",
            "summary": "A factual summary.",
            "score": null
        }
    ],
    "key_takeaways": [
        "A major development from the supplied articles."
    ]
}

Do not include Markdown, source links or additional JSON properties.
"""


SPORT_ORDER = [
    "Basketball",
    "Soccer",
    "American Football",
    "College Football",
    "Cricket",
    "Baseball",
]


def get_sources(article):
    """Return all source records associated with an article."""

    sources = article.get("sources")

    if isinstance(sources, list) and sources:
        return [
            source for source in sources
            if isinstance(source, dict)
        ]

    link = article.get("link") or article.get("url")

    if not link:
        return []

    return [{
        "title": article.get("title", "Original article"),
        "url": link,
        "source": article.get("source", "Original source"),
    }]


def build_article_payload(articles):
    """Create compact, numbered article data for the model."""

    payload = []

    for index, article in enumerate(articles, start=1):
        article_id = f"A{index}"

        payload.append({
            "id": article_id,
            "sport": article.get("sport", "Unknown"),
            "competition": article.get("competition", "Unknown"),
            "original_headline": article.get("title", ""),
            "article_summary": article.get("summary", ""),
            "published": (
                article.get("published")
                or article.get("published-date")
                or "Unknown"
            ),
            "sources": [
                source.get("source", "Unknown")
                for source in get_sources(article)
            ],
        })

    return payload


def request_summaries(articles):
    """Ask the OpenAI model to summarise the supplied articles."""

    payload = build_article_payload(articles)

    user_prompt = (
        "Create the SportsDesk AI briefing from these supplied articles.\n\n"
        "Return valid JSON only, with no Markdown fences or additional text.\n"
        "Return one story per article. Do not merge separate articles.\n"
        "Use the exact article IDs supplied below.\n"
        "Only include a score when it is explicitly stated in the article.\n\n"
        + json.dumps(payload, ensure_ascii=False)
    )

    response = client.responses.create(
        model=MODEL,
        instructions=SYSTEM_PROMPT,
        input=user_prompt,
        text={
            "format": {
                "type": "json_object"
            }
        },
        max_output_tokens=6000,
    )

    output = response.output_text

    if not output:
        raise RuntimeError("The AI returned an empty response.")

    try:
        result = json.loads(output)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            "The AI returned invalid JSON."
        ) from error

    if not isinstance(result, dict):
        raise RuntimeError("The AI response was not a JSON object.")

    if not isinstance(result.get("stories"), list):
        raise RuntimeError("The AI response is missing its stories list.")

    return result


def build_source_markdown(article):
    """Build source links from original article data, not AI output."""

    sources = get_sources(article)

    if not sources:
        return ""

    source_lines = []
    seen_urls = set()

    for source in sources:
        url = source.get("url", "")

        if not isinstance(url, str):
            continue

        url = url.strip()

        if not url or url in seen_urls:
            continue

        seen_urls.add(url)

        source_name = (
            source.get("source")
            or source.get("title")
            or "Original source"
        )

        source_name = str(source_name)
        source_name = source_name.replace("[", "").replace("]", "")

        source_lines.append(f"[{source_name}]({url})")

    if not source_lines:
        return ""

    return "Sources: " + " · ".join(source_lines)


def generate_markdown(articles, result):
    """Turn structured AI output into a source-linked newsletter."""

    article_lookup = {
        f"A{index}": article
        for index, article in enumerate(articles, start=1)
    }

    stories_by_sport = defaultdict(list)
    scores = []

    for story in result["stories"]:
        if not isinstance(story, dict):
            continue

        article_id = story.get("id")
        article = article_lookup.get(article_id)

        if article is None:
            continue

        sport = article.get("sport", "Other")

        headline = str(story.get("headline", "")).strip()
        summary = str(story.get("summary", "")).strip()

        if not headline or not summary:
            continue

        source_markdown = build_source_markdown(article)

        # Build the individual article section.
        section = [
            f"### {headline}",
            "",
            summary,
        ]

        if source_markdown:
            section.extend([
                "",
                source_markdown,
            ])

        stories_by_sport[sport].append("\n".join(section))

        # Collect explicitly reported scores separately.
        score = story.get("score")

        if isinstance(score, str) and score.strip():
            score_entry = f"- **{headline}:** {score.strip()}"

            if source_markdown:
                score_entry += f" — {source_markdown}"

            scores.append(score_entry)

    output = [
        "# SportsDesk AI",
        "",
        "## Your Daily Sports Briefing",
        "",
    ]

    # Dedicated scores section.
    if scores:
        output.extend([
            "## Scores & Results",
            "",
            "\n".join(scores),
            "",
        ])

    # Main sports sections in the preferred order.
    for sport in SPORT_ORDER:
        stories = stories_by_sport.get(sport, [])

        if not stories:
            continue

        output.extend([
            f"## {sport}",
            "",
            "\n\n".join(stories),
            "",
        ])

    # Include any unexpected sections after the main sports.
    for sport, stories in stories_by_sport.items():
        if sport in SPORT_ORDER or not stories:
            continue

        output.extend([
            f"## {sport}",
            "",
            "\n\n".join(stories),
            "",
        ])

    # Key takeaways.
    takeaways = result.get("key_takeaways", [])

    if isinstance(takeaways, list):
        valid_takeaways = [
            takeaway.strip()
            for takeaway in takeaways[:5]
            if isinstance(takeaway, str) and takeaway.strip()
        ]

        if valid_takeaways:
            output.extend([
                "## Key Takeaways",
                "",
            ])

            for takeaway in valid_takeaways:
                output.append(f"- {takeaway}")

            output.append("")

    return "\n".join(output).strip()


def send_to_agent(articles):
    """
    Generate the Markdown briefing.

    This preserves the function name used by the existing main.py.
    """

    if not articles:
        return "# SportsDesk AI\n\nNo suitable articles were found today."

    result = request_summaries(articles)

    briefing = generate_markdown(articles, result)

    if not briefing.strip():
        raise RuntimeError(
            "The AI did not produce any usable newsletter stories."
        )

    return briefing
