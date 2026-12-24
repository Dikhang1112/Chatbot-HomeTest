import hashlib
import logging
import math
import time
from pathlib import Path

import httpx2
from google import genai
from google.genai import errors, types

EMBEDDING_MODEL = "models/gemini-embedding-2"
# File Search counts words split by whitespace as tokens, and allows at most 512 per chunk.
MAX_TOKENS_PER_CHUNK = 300
MAX_OVERLAP_TOKENS = 30
REQUEST_TIMEOUT_MS = 60_000
REQUEST_ATTEMPTS = 7
POLL_SECONDS = 2
UPLOAD_TIMEOUT_SECONDS = 300
# API error responses, and network failures such as a timeout.
GEMINI_ERRORS = (errors.APIError, httpx2.HTTPError)

logger = logging.getLogger(__name__)


def create_client(api_key: str) -> genai.Client:
    http_options = types.HttpOptions(
        timeout=REQUEST_TIMEOUT_MS,
        retry_options=types.HttpRetryOptions(attempts=REQUEST_ATTEMPTS),
    )
    return genai.Client(api_key=api_key, http_options=http_options)


def find_or_create_store(client: genai.Client, display_name: str) -> str:
    for store in client.file_search_stores.list():
        if store.display_name == display_name:
            return store.name

    store = client.file_search_stores.create(
        config={"display_name": display_name, "embedding_model": EMBEDDING_MODEL}
    )
    logger.info("Created store %s", store.name)
    return store.name


def list_documents(client: genai.Client, store_name: str) -> list[types.Document]:
    pager = client.file_search_stores.documents.list(parent=store_name, config={"page_size": 20})
    return list(pager)


def hash_content(markdown: str) -> str:
    return hashlib.sha256(markdown.encode("utf-8")).hexdigest()


def estimate_chunks(markdown: str) -> int:
    word_count = len(markdown.split())
    if word_count <= MAX_TOKENS_PER_CHUNK:
        return 1
    new_words_per_chunk = MAX_TOKENS_PER_CHUNK - MAX_OVERLAP_TOKENS
    return 1 + math.ceil((word_count - MAX_TOKENS_PER_CHUNK) / new_words_per_chunk)


def upload_article(client: genai.Client, store_name: str, article: dict, folder: Path) -> int:
    path = folder / f"{article['id']}.md"
    markdown = path.read_text(encoding="utf-8")

    operation = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store_name,
        file=path,
        config={
            "display_name": path.name,
            "mime_type": "text/markdown",
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": MAX_TOKENS_PER_CHUNK,
                    "max_overlap_tokens": MAX_OVERLAP_TOKENS,
                }
            },
            "custom_metadata": [
                {"key": "article_id", "string_value": str(article["id"])},
                {"key": "content_hash", "string_value": hash_content(markdown)},
                {"key": "article_url", "string_value": article["html_url"]},
            ],
        },
    )

    deadline = time.monotonic() + UPLOAD_TIMEOUT_SECONDS
    while not operation.done:
        if time.monotonic() > deadline:
            raise TimeoutError(f"Not indexed after {UPLOAD_TIMEOUT_SECONDS} seconds")
        time.sleep(POLL_SECONDS)
        operation = client.operations.get(operation)
    if operation.error:
        raise RuntimeError(f"Indexing failed: {operation.error}")

    return estimate_chunks(markdown)


def upload_articles(
    client: genai.Client, store_name: str, articles: list[dict], folder: Path
) -> tuple[set[str], int]:
    uploaded_ids = set()
    chunk_count = 0
    for article in articles:
        try:
            chunk_count += upload_article(client, store_name, article, folder)
            uploaded_ids.add(str(article["id"]))
            logger.info("Uploaded %s.md (%d/%d)", article["id"], len(uploaded_ids), len(articles))
        # The SDK raises ValueError when an upload is cut off. The last two come from upload_article.
        except (*GEMINI_ERRORS, ValueError, TimeoutError, RuntimeError) as error:
            logger.error("Upload failed for %s.md: %r", article["id"], error)
    return uploaded_ids, chunk_count


def delete_documents(client: genai.Client, documents: list[types.Document]) -> bool:
    try:
        for document in documents:
            # force also deletes the chunks of the document.
            client.file_search_stores.documents.delete(name=document.name, config={"force": True})
            logger.info("Deleted %s (%s)", document.display_name, document.name)
    except GEMINI_ERRORS as error:
        logger.error("Delete failed for %s: %r", document.name, error)
        return False
    return True
