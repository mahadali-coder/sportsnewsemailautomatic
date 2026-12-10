
import json
import logging
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo


from playwright.sync_api import sync_playwright


logger = logging.getLogger(__name__)
LOCAL_TIMEZONE = ZoneInfo("Europe/Istanbul")

BASE = "https://site.api.espn.com/apis/site/v2/sports"

SCOREBOARD_ENDPOINTS = {
    "Basketball": f"{BASE}/basketball/nba/scoreboard",
    "Soccer": f"{BASE}/soccer/all/scoreboard",
    "American Football": f"{BASE}/football/nfl/scoreboard",
    "College Football": f"{BASE}/football/college-football/scoreboard",
    "Baseball": f"{BASE}/baseball/mlb/scoreboard",
    "Cricket": f"{BASE}/cricket/scorepanel",
}


def get_competition(competition, sport, event):
    if not isinstance(competition, dict):
        competition = {}

    return (
        competition.get("name")
        or competition.get("abbreviation")
        or competition.get("description")
        or competition.get("shortDescription")
        or competition.get("altGameNote")
        or event.get("altGameNote")
        or {
            "Basketball": "NBA",
            "American Football": "NFL",
            "College Football": "College Football",
            "Baseball": "MLB",
            "Soccer": "Soccer",
            "Cricket": "Cricket",
        }.get(sport, sport)
    )



def get_competitors(competition):
    competitors = competition.get("competitors", [])
    teams = []

    for competitor in competitors:
        if not isinstance(competitor, dict):
            continue

        team_data = competitor.get("team", {})

        team_name = (
            team_data.get("displayName")
            or team_data.get("name")
            or competitor.get("displayName")
            or "Unknown team"
        )

        raw_score = competitor.get("score")

        # Treat missing or empty scores as unavailable.
        score = (
            str(raw_score).strip()
            if raw_score is not None
            else None
        )

        if not score:
            score = None

        teams.append({
            "team": team_name,
            "score": score,
            "winner": competitor.get("winner", False),
            "home_away": competitor.get("homeAway"),
        })

    return teams

def normalise_event(event, sport):
    competitions = event.get("competitions", [])

    if not competitions:
        return None

    competition = competitions[0]

    status_data = competition.get("status", {})
    status_type = status_data.get("type", {})

    state = status_type.get("state", "unknown")

    if state == "pre":
        status = "Scheduled"
    elif state == "in":
        status = "Live"
    elif state == "post":
        status = "Completed"
    else:
        status = status_type.get("description", "Unknown")

    teams = get_competitors(competition)

    if len(teams) < 2:
        return None

    # Scheduled games must not display placeholder zero scores.
    if state == "pre":
        for team in teams:
            team["score"] = None

    return {
        "sport": sport,
        "event_id": event.get("id"),
        "name": event.get("name", "Unknown fixture"),
        "date": event.get("date"),
        "status": status,
        "state": state,
        "competition": get_competition(competition, sport, event),
        "teams": teams,
        "source": "ESPN",
        "url": (
            f"https://www.espn.com/"
            f"{'nba' if sport == 'Basketball' else 'sports'}/"
        ),
    }


def fetch_json(page, url, date=None):
    if date:
        url = f"{url}?{urlencode({'dates': date})}"

    response = page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=30000,
    )

    if response is None or response.status != 200:
        logger.warning("ESPN request failed: %s", url)
        return None

    try:
        return json.loads(page.locator("body").inner_text())
    except json.JSONDecodeError:
        logger.warning("ESPN returned invalid JSON: %s", url)
        return None


def fetch_cricket_events(page, date):
    data = fetch_json(
        page,
        SCOREBOARD_ENDPOINTS["Cricket"],
        date,
    )

    if not data:
        return []

    scores = data.get("scores", [])

    if isinstance(scores, dict):
        scores = [scores]

    events = []

    for score_group in scores:
        if isinstance(score_group, dict):
            events.extend(score_group.get("events", []))

    return events


def fetch_sport_events(page, sport, date):
    data = fetch_json(
        page,
        SCOREBOARD_ENDPOINTS[sport],
        date,
    )

    if not data:
        return []

    return data.get("events", [])


def get_scoreboards(date=None):
    if date is None:
        now = datetime.now(LOCAL_TIMEZONE)
        dates = [
            (now.date() + timedelta(days=offset)).strftime("%Y%m%d")
            for offset in (-1, 0, 1)
        ]
    else:
        dates = [date]

    results = []
    seen_events = set()

    with sync_playwright() as playwright:
        browser = playwright.firefox.launch(headless=True)
        page = browser.new_page()

        try:
            for current_date in dates:
                for sport in SCOREBOARD_ENDPOINTS:
                    try:
                        if sport == "Cricket":
                            events = fetch_cricket_events(page, current_date)
                        else:
                            events = fetch_sport_events(
                                page, sport, current_date
                            )

                        for event in events:
                            if not isinstance(event, dict):
                                continue

                            event_id = (
                                sport,
                                event.get("id"),
                            )

                            if event_id in seen_events:
                                continue

                            match = normalise_event(event, sport)

                            if match:
                                results.append(match)
                                seen_events.add(event_id)

                    except Exception:
                        logger.exception(
                            "Failed to collect %s for %s",
                            sport,
                            current_date,
                        )

        finally:
            browser.close()

    return results

def get_event_datetime(match):
    event_date = match.get("date")

    if not event_date:
        return None

    try:
        event_time = datetime.fromisoformat(
            event_date.replace("Z", "+00:00")
        )

        if event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)

        return event_time.astimezone(LOCAL_TIMEZONE)

    except (ValueError, TypeError):
        logger.warning(
            "Invalid event date for %s: %s",
            match.get("name"),
            event_date,
        )
        return None
    
def select_scoreboard_matches(matches, max_per_sport=3):
    now = datetime.now(LOCAL_TIMEZONE)
    cutoff = now - timedelta(hours=12)

    selected = []

    for sport in SCOREBOARD_ENDPOINTS:
        sport_matches = []

        for match in matches:
            if match["sport"] != sport:
                continue

            event_time = get_event_datetime(match)

            if not event_time:
                continue

            is_live = match["status"] == "Live"

            is_recent_result = (
                match["status"] == "Completed"
                and cutoff <= event_time <= now
            )

            if is_live or is_recent_result:
                sport_matches.append(match)

        sport_matches.sort(
            key=lambda match: match["status"] != "Live"
        )

        selected.extend(sport_matches[:max_per_sport])

    return selected


def select_upcoming_matches(matches, max_per_sport=2):
    now = datetime.now(LOCAL_TIMEZONE)
    upcoming_limit = now + timedelta(hours=24)

    selected = []

    for sport in SCOREBOARD_ENDPOINTS:
        sport_matches = []

        for match in matches:
            if match["sport"] != sport:
                continue

            event_time = get_event_datetime(match)

            if not event_time:
                continue

            if (
                match["status"] == "Scheduled"
                and now <= event_time <= upcoming_limit
            ):
                sport_matches.append(match)

        sport_matches.sort(
            key=lambda match: get_event_datetime(match)
        )

        selected.extend(sport_matches[:max_per_sport])

    return selected

def print_scoreboards(matches):
    for sport in SCOREBOARD_ENDPOINTS:
        sport_matches = [
            match for match in matches
            if match["sport"] == sport
        ]

        print(f"\n{'=' * 50}")
        print(sport)

        if not sport_matches:
            print("No fixtures or results available.")
            continue

        for match in sport_matches:
            print(f"\n{match['name']}")
            print("Status:", match["status"])
            print("Competition:", match["competition"] or "Not provided")

            for team in match["teams"]:
                if team["score"] is not None:
                    print(f"  {team['team']}: {team['score']}")
                else:
                    print(f"  {team['team']}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    matches = get_scoreboards()

    print("Total matches collected:", len(matches))

    selected_matches = select_scoreboard_matches(matches)
    upcoming_matches = select_upcoming_matches(matches)

    print("\nRelevant live/results matches:", len(selected_matches))
    print("\nLIVE & RESULTS")
    print_scoreboards(selected_matches)

    print("\nUPCOMING FIXTURES")
    print_scoreboards(upcoming_matches)
