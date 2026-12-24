import logging

import requests

ARTICLES_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100"
TIMEOUT_SECONDS = 20

logger = logging.getLogger(__name__)


def fetch_articles() -> list[dict]:
    all_articles = []
    reported_counts = set()
    next_page_url = ARTICLES_URL
    while next_page_url:
        response = requests.get(next_page_url, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        page_data = response.json()
        # Combine data
        all_articles.extend(page_data["articles"])
        reported_counts.add(page_data["count"])
        next_page_url = page_data["next_page"]

    unique_article_ids = {article["id"] for article in all_articles}
    if reported_counts != {len(unique_article_ids)}:
        raise RuntimeError(
            f"Incomplete fetch: received {len(unique_article_ids)} unique articles, "
            f"API counts were {reported_counts}"
        )

    published_articles = []
    for article in all_articles:
        if not article["draft"] and article["body"]:
            published_articles.append(article)

    skipped = len(all_articles) - len(published_articles)
    logger.info("Received %d articles from Zendesk, skipped %d", len(all_articles), skipped)
    return published_articles
