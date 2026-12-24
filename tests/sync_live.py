import os
import uuid

from src.converter import save_articles
from src.sync import read_metadata, sync_articles
from src.uploader import create_client, find_or_create_store, list_documents, upload_article


def make_article(article_id, body):
    url = f"https://example.com/{article_id}"
    return {"id": article_id, "title": "Test", "html_url": url, "body": body}


def test_sync_adds_skips_updates_and_deletes(tmp_path):
    first, second, third = [make_article(number, "<p>Text</p>") for number in (1, 2, 3)]
    client = create_client(os.environ["API_KEY"].strip())
    # A random name means this is always a new store, never the production one.
    store_name = find_or_create_store(client, f"optibot-test-{uuid.uuid4()}")
    try:
        articles = [first, second, third]
        save_articles(articles, tmp_path)
        counts = sync_articles(client, store_name, articles, tmp_path)
        assert counts == {"added": 3, "updated": 0, "skipped": 0, "deleted": 0}

        counts = sync_articles(client, store_name, articles, tmp_path)
        assert counts == {"added": 0, "updated": 0, "skipped": 3, "deleted": 0}

        # The first article changes, the second has a leftover duplicate, the third is gone.
        upload_article(client, store_name, second, tmp_path)
        articles = [make_article(1, "<p>New text</p>"), second]
        save_articles(articles, tmp_path)
        counts = sync_articles(client, store_name, articles, tmp_path)
        assert counts == {"added": 0, "updated": 1, "skipped": 1, "deleted": 1}

        documents = list_documents(client, store_name)
        assert sorted(read_metadata(doc)["article_id"] for doc in documents) == ["1", "2"]
    finally:
        # force also deletes the documents inside the store.
        client.file_search_stores.delete(name=store_name, config={"force": True})
