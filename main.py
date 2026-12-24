import logging
import os
import sys
from pathlib import Path

import requests

from src.converter import save_articles
from src.report import publish_run
from src.scraper import fetch_articles
from src.sync import sync_articles
from src.uploader import GEMINI_ERRORS, create_client, find_or_create_store

MARKDOWN_FOLDER = Path("articles-md")
STORE_DISPLAY_NAME = "optibot-articles"

logger = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        stream=sys.stdout,
    )
    # httpx2, the HTTP client inside google-genai, logs every request at INFO level.
    logging.getLogger("httpx2").setLevel(logging.WARNING)

    api_key = os.environ.get("API_KEY", "").strip()
    if not api_key:
        logger.error("The API_KEY environment variable is missing or empty")
        return 1

    try:
        articles = fetch_articles()
        logger.info("Articles fetched: %d", len(articles))
        saved_count = save_articles(articles, MARKDOWN_FOLDER)
        logger.info("Markdown files saved: %d", saved_count)

        client = create_client(api_key)
        store_name = find_or_create_store(client, STORE_DISPLAY_NAME)
        counts = sync_articles(client, store_name, articles, MARKDOWN_FOLDER)
    except (requests.RequestException, *GEMINI_ERRORS, RuntimeError) as error:
        logger.error("Run failed: %r", error)
        publish_run(f"FAILED {type(error).__name__}")
        return 1
    except Exception as error:
        # Any other exception is a bug: Python prints its traceback and exits 1.
        publish_run(f"FAILED {type(error).__name__}")
        raise

    publish_run("OK " + " ".join(f"{name}={count}" for name, count in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
