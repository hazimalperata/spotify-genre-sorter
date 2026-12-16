import json

import requests

from spotify_genre_sorter import lastfm


class FakeResponse:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json_data = json_data or {}

    def json(self):
        return self._json_data


def test_fetch_artist_genres_returns_lowercased_tags(tmp_path, monkeypatch):
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)

    def fake_get(url, params, timeout):
        return FakeResponse(200, {"toptags": {"tag": [{"name": "Alternative Rock"}, {"name": "Art Rock"}]}})

    monkeypatch.setattr(lastfm.requests, "get", fake_get)

    result = lastfm.fetch_artist_genres(["Radiohead"], "fake-key")

    assert result == {"Radiohead": ["alternative rock", "art rock"]}


def test_fetch_artist_genres_limits_to_five_tags(tmp_path, monkeypatch):
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)
    tags = [{"name": f"tag{i}"} for i in range(10)]
    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeResponse(200, {"toptags": {"tag": tags}}))

    result = lastfm.fetch_artist_genres(["Some Artist"], "fake-key")

    assert result["Some Artist"] == ["tag0", "tag1", "tag2", "tag3", "tag4"]


def test_fetch_artist_genres_returns_empty_list_on_non_200(tmp_path, monkeypatch):
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeResponse(500, {}))

    result = lastfm.fetch_artist_genres(["Unknown Artist"], "fake-key")

    assert result == {"Unknown Artist": []}


def test_fetch_artist_genres_returns_empty_list_on_request_exception(tmp_path, monkeypatch):
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)

    def raise_exc(url, params, timeout):
        raise requests.RequestException("boom")

    monkeypatch.setattr(lastfm.requests, "get", raise_exc)

    result = lastfm.fetch_artist_genres(["Flaky Artist"], "fake-key")

    assert result == {"Flaky Artist": []}


def test_fetch_artist_genres_dedupes_names_and_calls_api_once_per_artist(tmp_path, monkeypatch):
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)
    call_count = {"n": 0}

    def fake_get(url, params, timeout):
        call_count["n"] += 1
        return FakeResponse(200, {"toptags": {"tag": [{"name": "rock"}]}})

    monkeypatch.setattr(lastfm.requests, "get", fake_get)

    lastfm.fetch_artist_genres(["Radiohead", "Radiohead", None, ""], "fake-key")

    assert call_count["n"] == 1


def test_fetch_artist_genres_uses_cache_on_second_call(tmp_path, monkeypatch):
    cache_path = tmp_path / "cache.json"
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(cache_path))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)
    call_count = {"n": 0}

    def fake_get(url, params, timeout):
        call_count["n"] += 1
        return FakeResponse(200, {"toptags": {"tag": [{"name": "rock"}]}})

    monkeypatch.setattr(lastfm.requests, "get", fake_get)

    lastfm.fetch_artist_genres(["Radiohead"], "fake-key")
    assert call_count["n"] == 1
    assert json.loads(cache_path.read_text(encoding="utf-8")) == {"Radiohead": ["rock"]}

    lastfm.fetch_artist_genres(["Radiohead"], "fake-key")
    assert call_count["n"] == 1


def test_fetch_artist_genres_handles_malformed_json(tmp_path, monkeypatch):
    """Test that malformed JSON from response.json() is handled gracefully."""
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)

    class FakeBadJsonResponse:
        def __init__(self):
            self.status_code = 200

        def json(self):
            raise ValueError("bad json")

    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeBadJsonResponse())

    result = lastfm.fetch_artist_genres(["Bad JSON Artist"], "fake-key")

    assert result == {"Bad JSON Artist": []}


def test_fetch_artist_genres_handles_single_tag_dict(tmp_path, monkeypatch):
    """Test that a single tag returned as a dict (Last.fm quirk) is handled correctly."""
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)

    # When artist has exactly one tag, Last.fm returns tag as a dict, not a list
    monkeypatch.setattr(
        lastfm.requests,
        "get",
        lambda url, params, timeout: FakeResponse(200, {"toptags": {"tag": {"name": "Solo Genre"}}}),
    )

    result = lastfm.fetch_artist_genres(["Single Tag Artist"], "fake-key")

    assert result == {"Single Tag Artist": ["solo genre"]}


def test_fetch_artist_genres_does_not_cache_transient_failures(tmp_path, monkeypatch):
    cache_path = tmp_path / "cache.json"
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(cache_path))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeResponse(500, {}))

    assert lastfm.fetch_artist_genres(["A"], "k") == {"A": []}
    assert not cache_path.exists()

    # Last.fm rate limit (error 29) arrives as a JSON body, not an HTTP error.
    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeResponse(200, {"error": 29, "message": "Rate limit"}))
    assert lastfm.fetch_artist_genres(["A"], "k") == {"A": []}
    assert not cache_path.exists()

    # A later successful run fetches again.
    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeResponse(200, {"toptags": {"tag": [{"name": "rock"}]}}))
    assert lastfm.fetch_artist_genres(["A"], "k") == {"A": ["rock"]}


def test_fetch_artist_genres_caches_artist_not_found(tmp_path, monkeypatch):
    cache_path = tmp_path / "cache.json"
    monkeypatch.setattr(lastfm, "CACHE_PATH", str(cache_path))
    monkeypatch.setattr(lastfm.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(lastfm.requests, "get", lambda url, params, timeout: FakeResponse(200, {"error": 6, "message": "not found"}))

    assert lastfm.fetch_artist_genres(["Nobody"], "k") == {"Nobody": []}
    assert json.loads(cache_path.read_text(encoding="utf-8")) == {"Nobody": []}
