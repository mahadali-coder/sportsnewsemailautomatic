# SportsDesk AI

An automated, AI-powered sports news briefing built with Python.

SportsDesk AI collects sports news from RSS feeds, filters and ranks articles by sport and importance, groups similar coverage, and generates a daily HTML email newsletter. It also integrates ESPN scoreboards to provide live results, completed matches, and upcoming fixtures.

## Features

- RSS news collection from multiple publishers.
- Sport-specific article classification.
- Exclusion of unrelated sports.
- Major-story filtering for baseball.
- Exact and similar-story deduplication.
- Freshness and importance-based article ranking.
- AI-generated article summaries using the OpenAI API.
- Original source links preserved in the newsletter.
- ESPN scoreboard integration for live results and upcoming fixtures.
- HTML email formatting.
- Email delivery through Resend.
- Automated tests using pytest.

## Supported sports

- Basketball
- Soccer
- American Football (NFL)
- College Football
- Cricket
- Baseball (major stories only)

Horse racing, motorsports, boxing, MMA, and other unrelated sports are excluded.

## Project structure

```text
sportsemail/
├── main.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── collectors/
│   ├── __init__.py
│   ├── news.py
│   └── scores.py
│
├── agent/
│   ├── __init__.py
│   ├── classifier.py
│   ├── deduplicator.py
│   ├── selector.py
│   └── summariser.py
│
├── email_service/
│   ├── __init__.py
│   ├── formatter.py
│   └── sender.py
│
└── tests/
    ├── __init__.py
    ├── test_classifier.py
    ├── test_collector.py
    ├── test_formatter.py
    ├── test_selector.py
    └── test_deduplicator.py
```

## Technologies

- Python
- OpenAI API
- RSS and Feedparser
- ESPN scoreboard data
- Playwright
- Requests
- Markdown
- Bleach
- Resend
- Pytest

## Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd sportsemail
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

The scoreboard collector uses Playwright with Firefox. Install Playwright and its Firefox browser:

```bash
pip install playwright
playwright install firefox
```

## Configuration

Create a `.env` file in the project root, using `.env.example` as a template.

Configure the following variables:

```text
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini
RESEND_API_KEY=your_resend_api_key
EMAIL_FROM=your_verified_sender_address
EMAIL_TO=your_email_address
SEND_EMAIL=true
```

Set `SEND_EMAIL=false` to generate the newsletter without sending it.

**Never commit your real `.env` file or expose API keys publicly.**

## Running

Run the application:

```bash
python main.py
```

The application:

1. Collects sports news from RSS feeds.
2. Processes and selects relevant articles.
3. Generates AI summaries.
4. Retrieves ESPN scoreboard information.
5. Builds the HTML newsletter.
6. Saves a local preview as `preview.html`.
7. Sends the email when sending is enabled.

Email delivery requires valid OpenAI and Resend API credentials.

## Testing

Run the automated test suite:

```bash
pytest -v
```

## How it works

1. RSS feeds are collected from multiple publishers.
2. Exact duplicate articles are removed.
3. Articles are classified by sport.
4. Similar stories are grouped to reduce repetitive coverage.
5. Articles are ranked by freshness and importance.
6. Selected articles are summarised using the OpenAI API.
7. ESPN scoreboard data is collected and organised.
8. The newsletter is formatted as HTML.
9. The completed newsletter is delivered through Resend when email sending is enabled.

## Limitations

- AI-generated summaries may contain inaccuracies.
- Source articles are not independently fact-checked.
- RSS feed availability depends on external publishers.
- ESPN scoreboard data depends on the availability and accuracy of its endpoints.
- Baseball coverage is intentionally restricted to major developments.

## Project status

SportsDesk AI is a personal software project combining automated news collection, AI-assisted summarisation, sports data integration, and email delivery.
