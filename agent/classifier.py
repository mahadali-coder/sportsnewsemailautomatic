
import re
from collections import Counter


SUPPORTED_SPORTS = {
    "Basketball",
    "Soccer",
    "American Football",
    "College Football",
    "Cricket",
    "Baseball",
}


SPORT_KEYWORDS = {
    "Basketball": [
        "nba", "wnba", "ncaa basketball", "march madness",
        "euroleague", "fiba basketball", "basketball",
        "celtics", "lakers", "warriors", "bulls", "knicks",
        "bucks", "nuggets", "mavericks", "suns", "76ers",
        "sixers", "cavaliers", "cavs", "timberwolves",
        "grizzlies", "hawks", "heat", "magic", "nets",
        "raptors", "spurs", "thunder", "trail blazers",
        "clippers", "kings", "pelicans", "jazz", "hornets",
        "pistons", "rockets",
    ],

    "Soccer": [
        "premier league", "champions league", "europa league",
        "conference league", "la liga", "bundesliga", "serie a",
        "ligue 1", "super lig", "süper lig", "fa cup",
        "carabao cup", "fifa world cup", "fifa club world cup",
        "euros", "copa america", "afcon", "uefa", "soccer",
        "association football", "football club", "fc barcelona",
        "real madrid", "manchester united", "manchester city",
        "liverpool", "arsenal", "chelsea", "tottenham",
        "newcastle united", "aston villa", "west ham",
        "brighton", "everton", "bayern munich",
        "borussia dortmund", "bayer leverkusen", "inter milan",
        "ac milan", "juventus", "napoli", "atletico madrid",
        "barcelona", "sevilla", "valencia", "betis",
        "paris saint-germain", "psg", "galatasaray",
        "fenerbahce", "beşiktaş", "besiktas", "trabzonspor",
        "transfer window", "transfermarkt",
    ],

    "American Football": [
        "nfl", "super bowl", "afc championship",
        "nfc championship", "quarterback", "touchdown",
        "field goal", "interception", "passing yards",
        "rushing yards", "wide receiver", "offensive line",
        "defensive line", "running back", "tight end",
        "pro bowl", "kansas city chiefs", "philadelphia eagles",
        "buffalo bills", "dallas cowboys", "san francisco 49ers",
        "baltimore ravens", "detroit lions", "green bay packers",
        "new england patriots", "pittsburgh steelers",
        "cincinnati bengals", "los angeles rams",
        "los angeles chargers", "new york giants",
        "new york jets", "miami dolphins", "chicago bears",
        "denver broncos", "seattle seahawks",
    ],

    "College Football": [
        "college football", "cfp", "college football playoff",
        "bowl game", "bowl games", "sec championship",
        "big ten championship", "acc championship",
        "big 12 championship", "rose bowl", "sugar bowl",
        "orange bowl", "cotton bowl", "peach bowl",
        "fiesta bowl", "alabama crimson tide", "georgia bulldogs",
        "ohio state buckeyes", "michigan wolverines",
        "texas longhorns", "texas a&m aggies", "oregon ducks",
        "notre dame fighting irish", "clemson tigers",
        "penn state nittany lions", "byu cougars",
        "indiana hoosiers", "lsu tigers",
        "florida state seminoles",
    ],

    "Cricket": [
        "cricket", "test match", "test series",
        "one day international", "odi", "t20 international",
        "t20i", "ashes", "ipl", "indian premier league",
        "big bash league", "bbl", "pakistan super league",
        "psl", "county championship", "world test championship",
        "cricket world cup", "champions trophy", "wicket",
        "wickets", "bowler", "bowling", "batsman", "batter",
        "innings", "run rate", "powerplay", "lbw",
        "duckworth lewis", "duckworth-lewis", "boundary",
        "boundaries", "six-hitting", "cricketer", "cricketers",
        "virat kohli", "rohit sharma", "steve smith",
        "pat cummins", "ben stokes", "joe root",
        "jasprit bumrah", "shubman gill", "trent boult",
        "mitchell starc",
    ],

    "Baseball": [
        "mlb", "major league baseball", "world series",
        "american league", "national league", "home run",
        "home runs", "grand slam", "pitcher", "pitching",
        "inning", "innings", "baseball", "spring training",
        "all-star game", "all star game", "no-hitter",
        "perfect game", "walk-off", "batting average",
        "strikeout", "strikeouts", "new york yankees",
        "los angeles dodgers", "boston red sox", "chicago cubs",
        "atlanta braves", "houston astros", "new york mets",
        "philadelphia phillies", "san diego padres",
    ],
}


BASEBALL_MAJOR_KEYWORDS = [
    "world series",
    "record-breaking",
    "record breaking",
    "sets record",
    "breaks record",
    "historic record",
    "blockbuster trade",
    "major trade",
    "traded for",
    "acquires",
    "acquisition",
    "free agency",
    "free agent",
    "mvp",
    "cy young",
    "rookie of the year",
    "all-star",
    "all star",
    "postseason",
    "playoffs",
    "season-ending",
    "season ending",
    "retires",
    "retirement",
    "no-hitter",
    "perfect game",
]


EXCLUDED_SPORT_KEYWORDS = [
    "formula 1",
    "formula one",
    "f1",
    "grand prix",
    "motogp",
    "nascar",
    "indycar",
    "boxing",
    "boxer",
    "heavyweight fight",
    "mma",
    "ufc",
    "mixed martial arts",
    "horse racing",
    "horse race",
    "kentucky derby",
    "cheltenham festival",
    "golf",
    "pga tour",
    "liv golf",
    "tennis",
    "wimbledon",
    "us open tennis",
    "french open",
    "darts",
    "snooker",
    "chess",
    "rugby",
    "cycling",
    "tour de france",
]


def normalise_text(text):
    """Convert text into a consistent format for keyword matching."""
    if not text:
        return ""

    text = str(text).lower()
    text = text.replace("’", "'")
    text = re.sub(r"[^a-z0-9\s'-]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def contains_keyword(text, keyword):
    """Match complete words or phrases rather than partial words."""
    text = normalise_text(text)
    keyword = normalise_text(keyword)

    if not text or not keyword:
        return False

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(keyword)
        + r"(?![a-z0-9])"
    )

    return re.search(pattern, text) is not None


def find_sport_matches(text):
    """Return all sports with explicit keyword matches."""
    matches = []

    for sport, keywords in SPORT_KEYWORDS.items():
        if any(
            contains_keyword(text, keyword)
            for keyword in keywords
        ):
            matches.append(sport)

    return matches


def is_excluded_sport(text):
    return any(
        contains_keyword(text, keyword)
        for keyword in EXCLUDED_SPORT_KEYWORDS
    )


def normalise_metadata_sport(value):
    """Convert feed metadata into a supported sport."""
    if not value:
        return None

    value = normalise_text(value)

    aliases = {
        "basketball": "Basketball",
        "nba": "Basketball",
        "wnba": "Basketball",

        "soccer": "Soccer",
        "association football": "Soccer",

        "american football": "American Football",
        "nfl": "American Football",

        "college football": "College Football",
        "ncaa football": "College Football",
        "cfb": "College Football",

        "cricket": "Cricket",

        "baseball": "Baseball",
        "mlb": "Baseball",
    }

    return aliases.get(value)


def is_major_baseball_story(article):
    """
    Require a meaningful headline signal for baseball.

    Generic words such as 'signing' and 'injury' are deliberately
    insufficient on their own.
    """
    title = article.get("title", "")

    return any(
        contains_keyword(title, keyword)
        for keyword in BASEBALL_MAJOR_KEYWORDS
    )


def classify_article(article):
    """
    Classify one article.

    Returns a copied article with a normalised sport field,
    or None if it should be rejected.
    """
    title = article.get("title", "")
    summary = article.get("summary", "")

    if not title or not str(title).strip():
        return None

    # Reject excluded sports when they are the subject of the headline.
    if is_excluded_sport(title):
        return None

    metadata_sport = normalise_metadata_sport(
        article.get("sport") or article.get("category")
    )

    title_matches = find_sport_matches(title)

    # A headline explicitly identifying multiple sports is ambiguous.
    if len(title_matches) > 1:
        return None

    if title_matches:
        detected_sport = title_matches[0]

        # Reject conflicts between a clear headline and feed metadata.
        if metadata_sport and metadata_sport != detected_sport:
            return None

    else:
        # Use feed metadata when the headline is not independently clear.
        if not metadata_sport:
            return None

        detected_sport = metadata_sport

        # If a vague headline has strong evidence of a different sport,
        # reject it rather than guessing.
        summary_matches = find_sport_matches(summary)

        if (
            len(summary_matches) == 1
            and detected_sport not in summary_matches
        ):
            return None

        if len(summary_matches) > 1:
            return None

    # Baseball has an additional major-story filter.
    if (
        detected_sport == "Baseball"
        and not is_major_baseball_story(article)
    ):
        return None

    classified = article.copy()
    classified["sport"] = detected_sport

    return classified


def classify_articles(articles):
    """Classify articles and report the results."""
    classified_articles = []
    rejected_count = 0

    for article in articles:
        result = classify_article(article)

        if result is None:
            rejected_count += 1
            continue

        classified_articles.append(result)

    counts = Counter(
        article["sport"]
        for article in classified_articles
    )

    print("\nClassification results:")

    for sport in sorted(SUPPORTED_SPORTS):
        print(f"{sport}: {counts.get(sport, 0)}")

    print(f"Rejected articles: {rejected_count}")
    print(f"Accepted articles: {len(classified_articles)}")

    return classified_articles
