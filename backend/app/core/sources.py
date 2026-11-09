"""Feeds we ingest. Category is a hint; Gemini may re-classify each story."""

CATEGORIES = ("AI", "GLOBAL", "BD", "JOBS")

SOURCES = [
    {"name": "Hacker News", "feed_url": "https://hnrss.org/frontpage?points=100", "category": "AI", "trust": 1.5},
    {"name": "TechCrunch", "feed_url": "https://techcrunch.com/feed/", "category": "AI", "trust": 2.0},
    {
        "name": "Google News - AI",
        "feed_url": "https://news.google.com/rss/search?q=artificial%20intelligence%20when:1d&hl=en-US&gl=US&ceid=US:en",
        "category": "AI",
        "trust": 1.5,
    },
    {
        "name": "Google News - World",
        "feed_url": "https://news.google.com/rss/search?q=world%20news%20when:1d&hl=en-US&gl=US&ceid=US:en",
        "category": "GLOBAL",
        "trust": 1.5,
    },
    {
        "name": "Google News - Bangladesh",
        "feed_url": "https://news.google.com/rss/search?q=Bangladesh%20when:1d&hl=en-BD&gl=BD&ceid=BD:en",
        "category": "BD",
        "trust": 1.5,
    },
    {
        "name": "Google News - Tech hiring",
        "feed_url": "https://news.google.com/rss/search?q=tech%20hiring%20OR%20layoffs%20when:2d&hl=en-US&gl=US&ceid=US:en",
        "category": "JOBS",
        "trust": 1.0,
    },
]
