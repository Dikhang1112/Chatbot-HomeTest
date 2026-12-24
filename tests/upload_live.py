import os
import uuid

from google.genai import types

from src.uploader import (
    create_client,
    find_or_create_store,
    hash_content,
    list_documents,
    upload_article,
)


def test_uploaded_article_is_active_and_keeps_its_metadata(tmp_path):
    markdown = "# Sample\n\nArticle URL: https://example.com/1\n\nOne small article.\n"
    article = {"id": 1, "html_url": "https://example.com/1"}
    (tmp_path / "1.md").write_text(markdown, encoding="utf-8")

    client = create_client(os.environ["API_KEY"].strip())
    # A random name means this is always a new store, never the production one.
    store_name = find_or_create_store(client, f"optibot-test-{uuid.uuid4()}")
    try:
        upload_article(client, store_name, article, tmp_path)

        documents = list_documents(client, store_name)
        assert len(documents) == 1
        assert documents[0].state == types.DocumentState.STATE_ACTIVE
        assert documents[0].custom_metadata, "The document list has no custom_metadata"
        metadata = {item.key: item.string_value for item in documents[0].custom_metadata}
        assert metadata == {
            "article_id": "1",
            "content_hash": hash_content(markdown),
            "article_url": "https://example.com/1",
        }
    finally:
        # force also deletes the documents inside the store.
        client.file_search_stores.delete(name=store_name, config={"force": True})
