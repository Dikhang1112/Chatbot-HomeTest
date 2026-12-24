import re

import pytest
import requests

from src.report import publish_run

OLD_LINES = "2026-12-24 13:00:00 UTC OK old\n2026-12-23 13:00:00 UTC OK older\n"


class FakeGitHub:
    """Stands in for requests.get and requests.patch, and records the calls."""

    def __init__(self):
        self.status_code = 200
        self.calls = []

    def respond(self):
        response = requests.Response()
        response.status_code = self.status_code
        response.json = lambda: {"files": {"runs.log": {"content": OLD_LINES}}}
        return response

    def get(self, url, headers, timeout):
        self.calls.append(("GET", url, None))
        return self.respond()

    def patch(self, url, headers, json, timeout):
        self.calls.append(("PATCH", url, json))
        return self.respond()


@pytest.fixture
def github(monkeypatch):
    fake = FakeGitHub()
    monkeypatch.setattr(requests, "get", fake.get)
    monkeypatch.setattr(requests, "patch", fake.patch)
    monkeypatch.setenv("GIST_ID", "abc")
    monkeypatch.setenv("GIST_TOKEN", "secret-token")
    return fake


# The new line goes on top, and the older lines stay unchanged below it.
def test_new_line_goes_on_top(github):
    publish_run("OK added=0 updated=2 skipped=395 deleted=0")
    assert [method for method, _, _ in github.calls] == ["GET", "PATCH"]
    _, url, body = github.calls[1]
    assert url == "https://api.github.com/gists/abc"
    new_line, rest = body["files"]["runs.log"]["content"].split("\n", 1)
    pattern = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC OK added=0 updated=2 skipped=395 deleted=0"
    assert re.fullmatch(pattern, new_line)
    assert rest == OLD_LINES


# A missing or empty variable means no request, so `docker run -e API_KEY=...` still works.
@pytest.mark.parametrize("name", ["GIST_ID", "GIST_TOKEN"])
def test_missing_variable_skips_the_request(github, monkeypatch, name):
    monkeypatch.delenv(name)
    publish_run("OK")
    monkeypatch.setenv(name, "")
    publish_run("OK")
    assert github.calls == []


# An HTTP error is only a warning, and the token is never logged.
def test_http_error_does_not_raise(github, caplog):
    github.status_code = 401
    publish_run("OK")
    assert "HTTP status 401" in caplog.text
    assert "secret-token" not in caplog.text
