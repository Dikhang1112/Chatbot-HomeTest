import logging
from dataclasses import dataclass
from pathlib import Path

from google import genai
from google.genai import types

from src.uploader import delete_documents, hash_content, list_documents, upload_articles

logger = logging.getLogger(__name__)


@dataclass
class SyncPlan:
    added: list[str]
    updated: list[str]
    skipped: list[str]
    deleted: list[str]
    # Documents to delete, by article ID: old versions, duplicates, and removed articles.
    old_documents: dict[str, list[types.Document]]


def read_metadata(document: types.Document) -> dict[str, str]:
    return {item.key: item.string_value for item in document.custom_metadata or []}


def plan_sync(hashes: dict[str, str], documents: list[types.Document]) -> SyncPlan:
    documents_by_id = {}
    for document in documents:
        article_id = read_metadata(document).get("article_id", "unknown")
        documents_by_id.setdefault(article_id, []).append(document)

    added, updated, skipped = [], [], []
    old_documents = {}
    for article_id, content_hash in hashes.items():
        others = documents_by_id.pop(article_id, [])
        active = [doc for doc in others if doc.state == types.DocumentState.STATE_ACTIVE]
        current = [doc for doc in active if read_metadata(doc).get("content_hash") == content_hash]
        if current:
            skipped.append(article_id)
            others.remove(current[0])
        elif active:
            updated.append(article_id)
        else:
            added.append(article_id)
        if others:
            old_documents[article_id] = others

    # What is left in documents_by_id has no article at the source.
    deleted = list(documents_by_id)
    old_documents.update(documents_by_id)
    return SyncPlan(added, updated, skipped, deleted, old_documents)


def sync_articles(
    client: genai.Client, store_name: str, articles: list[dict], folder: Path
) -> dict[str, int]:
    if not articles:
        raise RuntimeError("No articles received, the store was not changed")

    hashes = {}
    for article in articles:
        markdown = (folder / f"{article['id']}.md").read_text(encoding="utf-8")
        hashes[str(article["id"])] = hash_content(markdown)
    plan = plan_sync(hashes, list_documents(client, store_name))

    ids_to_upload = set(plan.added + plan.updated)
    to_upload = [article for article in articles if str(article["id"]) in ids_to_upload]
    uploaded_ids, chunk_count = upload_articles(client, store_name, to_upload, folder)

    failed_ids = ids_to_upload - uploaded_ids
    cleaned_ids = set()
    for article_id, documents in plan.old_documents.items():
        # If the new version failed, the old one must stay.
        if article_id not in failed_ids and delete_documents(client, documents):
            cleaned_ids.add(article_id)

    counts = {
        "added": len(uploaded_ids.intersection(plan.added)),
        "updated": len(uploaded_ids.intersection(plan.updated)),
        "skipped": len(plan.skipped),
        "deleted": len(cleaned_ids.intersection(plan.deleted)),
    }
    logger.info("Sync result: %s", counts)
    logger.info("Files uploaded: %d of %d", len(uploaded_ids), len(to_upload))
    logger.info("Chunks embedded (estimated): %d", chunk_count)
    check_synced(client, store_name, hashes)
    return counts


def check_synced(client: genai.Client, store_name: str, hashes: dict[str, str]) -> None:
    documents = list_documents(client, store_name)
    logger.info("Documents in store: %d, articles: %d", len(documents), len(hashes))
    # When the store is in sync, a new plan has nothing left to do.
    plan = plan_sync(hashes, documents)
    if plan.added or plan.updated or plan.old_documents:
        raise RuntimeError(
            f"Store is not in sync: {len(plan.added)} to add, {len(plan.updated)} to update, "
            f"{len(plan.old_documents)} to clean up. The next run will retry"
        )
