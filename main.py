import logging
import sys
from pathlib import Path

from src.converter import save_articles
from src.scraper import fetch_articles

MARKDOWN_FOLDER = Path("articles-md")

logger = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        stream=sys.stdout,
    )
    try:
        articles = fetch_articles()
        logger.info("Articles fetched: %d", len(articles))
        file_count = save_articles(articles, MARKDOWN_FOLDER)
        logger.info("Markdown files saved: %d", file_count)
    except Exception:
        logger.exception("Run failed")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
