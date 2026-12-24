import logging
import os
from datetime import UTC, datetime

import requests

LOG_FILE = "runs.log"
TIMEOUT_SECONDS = 30

logger = logging.getLogger(__name__)


def publish_run(result: str) -> None:
    """Add one line about this run to the top of a public GitHub gist."""
    gist_id = os.environ.get("GIST_ID", "").strip()
    token = os.environ.get("GIST_TOKEN", "").strip()
    if not gist_id or not token:
        logger.info("GIST_ID or GIST_TOKEN is not set, the run log was not published")
        return

    url = f"https://api.github.com/gists/{gist_id}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    line = f"{datetime.now(UTC):%Y-%m-%d %H:%M:%S} UTC {result}\n"
    try:
        response = requests.get(url, headers=headers, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        old_lines = response.json()["files"][LOG_FILE]["content"]

        files = {LOG_FILE: {"content": line + old_lines}}
        response = requests.patch(
            url, headers=headers, json={"files": files}, timeout=TIMEOUT_SECONDS
        )
        response.raise_for_status()
    except requests.HTTPError as error:
        logger.warning("Run log not published: HTTP status %s", error.response.status_code)
    # Publishing must never fail the run. Only the type is logged, because the message of an
    # invalid header error can contain the token.
    except Exception as error:
        logger.warning("Run log not published: %s", type(error).__name__)
    else:
        logger.info("Run log published")
