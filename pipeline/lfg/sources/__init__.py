from .github_trending import GitHubTrending
from .hacker_news import HackerNewsShow

# Register new sources here (e.g. Arxiv()). The first one is the main list; the rest are extras appended after it.
SOURCES = {s.key: s for s in [GitHubTrending(), HackerNewsShow()]}
