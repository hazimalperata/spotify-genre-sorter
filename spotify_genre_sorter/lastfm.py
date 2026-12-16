import json
import os
import time

import requests

LASTFM_API_URL = "https://ws.audioscrobbler.com/2.0/"
CACHE_PATH = ".lastfm-genre-cache.json"
REQUEST_DELAY_SECONDS = 0.25
MAX_TAGS_PER_ARTIST = 5


def fetch_artist_genres(artist_names: list[str], api_key: str) -> dict[str, list[str]]:
    cache = _load_cache()
    genres_by_artist: dict[str, list[str]] = {}
    unique_names = list(dict.fromkeys(name for name in artist_names if name))
    for name in unique_names:
        if name in cache:
            genres_by_artist[name] = cache[name]
            continue
        tags = _fetch_top_tags(name, api_key)
        if tags is None:
            # Transient failure (network, HTTP error, rate limit): don't cache,
            # so the next run retries instead of treating the artist as tagless forever.
            genres_by_artist[name] = []
            time.sleep(REQUEST_DELAY_SECONDS)
            continue
        genres_by_artist[name] = tags
        cache[name] = tags
        _save_cache(cache)
        time.sleep(REQUEST_DELAY_SECONDS)
    return genres_by_artist


def _fetch_top_tags(artist_name: str, api_key: str) -> list[str] | None:
    """Return tags, [] if the artist has none/is unknown, None on transient failure."""
    params = {
        "method": "artist.gettoptags",
        "artist": artist_name,
        "api_key": api_key,
        "format": "json",
        "autocorrect": 1,
    }
    try:
        response = requests.get(LASTFM_API_URL, params=params, timeout=10)
    except requests.RequestException:
        return None
    if response.status_code != 200:
        return None
    try:
        data = response.json()
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if "error" in data:
        # Error 6 = artist not found (permanent). Anything else (rate limit,
        # service offline, bad key, ...) is transient/config and must not be cached.
        return [] if data["error"] == 6 else None
    tag = (data.get("toptags") or {}).get("tag", [])
    # Last.fm returns a dict when there's exactly one tag, list otherwise
    if isinstance(tag, dict):
        tags = [tag]
    else:
        tags = tag
    return [t["name"].lower() for t in tags[:MAX_TAGS_PER_ARTIST] if t.get("name")]


def _load_cache() -> dict[str, list[str]]:
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (ValueError, OSError):
            return {}
    return {}


def _save_cache(cache: dict[str, list[str]]) -> None:
    tmp_path = CACHE_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, CACHE_PATH)
