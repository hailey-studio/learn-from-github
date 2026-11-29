from .github_trending import GitHubTrending

# Register new sources here (e.g. HackerNews(), Arxiv()).
SOURCES = {s.key: s for s in [GitHubTrending()]}
