import pytest
import requests

from src.scraper import ARTICLES_URL, fetch_articles

PAGE_2_URL = "https://example.com/page2"


class MockData:
    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")

    def json(self):
        return self.data

@pytest.fixture
def pages(monkeypatch):
    """Replace requests.get with a fake that looks up its response by URL."""
    page_1 = {
        "count": 4,
        "next_page": PAGE_2_URL,
        "articles": [
            {"id": 1, "draft": False, "body": "<p>One</p>"},
            {"id": 2, "draft": True, "body": "<p>Draft</p>"},
        ],
    }
    page_2 = {
        "count": 4,
        "next_page": None,
        "articles": [
            {"id": 3, "draft": False, "body": "<p>Three</p>"},
            {"id": 4, "draft": False, "body": None},
        ],
    }
    responses = {
        ARTICLES_URL: MockData(page_1), 
        PAGE_2_URL: MockData(page_2)
        }

    def fake_get(url, timeout):
        return responses[url]

    monkeypatch.setattr(requests, "get", fake_get)
    return responses


def test_follows_pagination(pages):
    ids = [article["id"] for article in fetch_articles()]
    assert ids == [1, 3]


def test_skips_unusable_articles(pages):
    ids = [article["id"] for article in fetch_articles()]
    assert 2 not in ids  # draft
    assert 4 not in ids  # null body


def test_fails_on_http_error(pages):
    pages[PAGE_2_URL].status_code = 500
    with pytest.raises(requests.HTTPError):
        fetch_articles()


def test_fails_when_count_does_not_match(pages):
    pages[PAGE_2_URL].data["count"] = 5
    with pytest.raises(RuntimeError, match="Incomplete fetch"):
        fetch_articles()


def test_fails_when_duplicate_hides_missing_article(pages):
    # Four articles arrive and "count" is 4, but ID 1 came twice and ID 3 is missing.
    pages[PAGE_2_URL].data["articles"][0]["id"] = 1
    with pytest.raises(RuntimeError, match="Incomplete fetch"):
        fetch_articles()


def test_fails_when_article_is_removed_during_fetch(pages):
    # An article was removed after page 1, so ID 3 moved to page 1 and we missed it.
    pages[PAGE_2_URL].data["count"] = 3
    del pages[PAGE_2_URL].data["articles"][0]
    with pytest.raises(RuntimeError, match="Incomplete fetch"):
        fetch_articles()
