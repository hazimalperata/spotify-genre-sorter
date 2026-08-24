# Spotify Genre Sorter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a re-runnable Python CLI that reads a Spotify account's Liked Songs, classifies each track into one broad genre-family playlist based on its primary artist's genre tags, and keeps those playlists in sync without duplicates.

**Architecture:** A small package (`spotify_genre_sorter/`) with one module per responsibility — genre-keyword matching, OAuth, liked-songs fetching, playlist find/create/sync — orchestrated by `sync.run()` and exposed via a `cli.py` entry point. All Spotify API calls go through `spotipy.Spotify`; tests use hand-written fake clients (no network, no live-account dependency).

**Tech Stack:** Python 3.11+, `spotipy` (Spotify Web API), `python-dotenv` (env vars), `PyYAML` (genre map config), `pytest` (tests).

**Spec:** `docs/superpowers/specs/2026-08-24-spotify-genre-sorter-design.md`

## Global Constraints

- Genre-only classification (no audio-feature/mood sorting).
- One category per track — first matching keyword wins, no multi-category duplication.
- Additive only: never remove tracks from Liked Songs or from category playlists.
- Re-running must not create duplicate tracks or duplicate playlists.
- OAuth scopes: `user-library-read playlist-read-private playlist-modify-private playlist-modify-public`.
- Redirect URI: `http://127.0.0.1:8888/callback` (exact loopback IP, not `localhost`).
- New playlists are created **private** by default.
- The GitHub repo is created **public**, pushed under the `hazimalperata` account.
- Secrets (`.env`, `.cache-spotify-genre-sorter`) must never be committed.

---

### Task 1: Project scaffolding + genre-mapping module

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `genre_map.yaml`
- Create: `spotify_genre_sorter/__init__.py`
- Create: `spotify_genre_sorter/genres.py`
- Test: `tests/test_genres.py`

**Interfaces:**
- Produces: `load_genre_map(path: str) -> dict[str, list[str]]`, `match_category(artist_genres: list[str], genre_map: dict[str, list[str]]) -> str`

- [ ] **Step 1: Create the venv and base project files**

```bash
cd ~/PycharmProjects/spotify-genre-sorter
py -m venv .venv
source .venv/Scripts/activate
```

Note: on this machine `python` is not on PATH in Git Bash, only the `py` launcher is — use `py` for venv creation. After `source .venv/Scripts/activate`, the venv's own `python`/`pip`/`pytest` are on PATH and all later commands in this plan (`python -m spotify_genre_sorter`, `pytest`, etc.) work unchanged.

Create `requirements.txt`:

```
spotipy>=2.24
python-dotenv>=1.0
PyYAML>=6.0
pytest>=8.0
```

Create `.gitignore`:

```
.venv/
__pycache__/
*.pyc
.env
.cache-spotify-genre-sorter
.pytest_cache/
```

Create `.env.example`:

```
SPOTIFY_CLIENT_ID=your-client-id-here
SPOTIFY_CLIENT_SECRET=your-client-secret-here
```

- [ ] **Step 2: Install dependencies**

```bash
pip install -r requirements.txt
```

- [ ] **Step 3: Create the default genre map**

Create `genre_map.yaml` (order matters — first matching category wins, so put more specific/overlapping-prone categories like `Rock` before broad ones like `Pop`):

```yaml
Rock:
  - rock
  - metal
  - punk
  - grunge
  - emo
Rap/Hip-Hop:
  - hip hop
  - rap
  - trap
Electronic:
  - house
  - techno
  - edm
  - dubstep
  - electronic
Türkçe:
  - turkish
  - türkçe
R&B/Soul:
  - r&b
  - soul
Jazz:
  - jazz
Klasik/Enstrümantal:
  - classical
  - instrumental
  - piano
  - orchestra
Country/Folk:
  - country
  - folk
Pop:
  - pop
```

- [ ] **Step 4: Create package init**

Create `spotify_genre_sorter/__init__.py` (empty file).

- [ ] **Step 5: Write the failing tests**

Create `tests/test_genres.py`:

```python
import os
import pytest

from spotify_genre_sorter.genres import load_genre_map, match_category

GENRE_MAP_PATH = os.path.join(os.path.dirname(__file__), "..", "genre_map.yaml")


@pytest.fixture
def genre_map():
    return load_genre_map(GENRE_MAP_PATH)


def test_load_genre_map_returns_dict_of_lists(genre_map):
    assert "Rock" in genre_map
    assert isinstance(genre_map["Rock"], list)


def test_radiohead_alternative_rock_matches_rock(genre_map):
    assert match_category(["alternative rock", "art rock", "permanent wave"], genre_map) == "Rock"


def test_linkin_park_nu_metal_matches_rock(genre_map):
    assert match_category(["nu metal", "rap metal", "post-grunge"], genre_map) == "Rock"


def test_twenty_one_pilots_modern_rock_matches_rock(genre_map):
    assert match_category(["modern rock", "alternative pop rock"], genre_map) == "Rock"


def test_dance_pop_matches_pop_not_rock(genre_map):
    assert match_category(["dance pop"], genre_map) == "Pop"


def test_empty_genres_falls_to_other(genre_map):
    assert match_category([], genre_map) == "Other"


def test_unmatched_genre_falls_to_other(genre_map):
    assert match_category(["some obscure unclassified tag"], genre_map) == "Other"
```

- [ ] **Step 6: Run tests to verify they fail**

```bash
pytest tests/test_genres.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'spotify_genre_sorter.genres'`

- [ ] **Step 7: Implement `genres.py`**

Create `spotify_genre_sorter/genres.py`:

```python
import yaml


def load_genre_map(path: str) -> dict[str, list[str]]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def match_category(artist_genres: list[str], genre_map: dict[str, list[str]]) -> str:
    lowered_genres = [g.lower() for g in artist_genres]
    for category, keywords in genre_map.items():
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if any(keyword_lower in genre for genre in lowered_genres):
                return category
    return "Other"
```

- [ ] **Step 8: Run tests to verify they pass**

```bash
pytest tests/test_genres.py -v
```

Expected: PASS (7 tests)

- [ ] **Step 9: Commit**

```bash
git add requirements.txt .gitignore .env.example genre_map.yaml spotify_genre_sorter/ tests/test_genres.py
git commit -m "feat: add genre-mapping module with default category config"
```

---

### Task 2: Auth module

**Files:**
- Create: `spotify_genre_sorter/auth.py`
- Test: `tests/test_auth.py`

**Interfaces:**
- Produces: `require_env(name: str) -> str` (raises `RuntimeError` if missing), `get_spotify_client() -> spotipy.Spotify`

- [ ] **Step 1: Write the failing test**

Create `tests/test_auth.py`:

```python
import pytest

from spotify_genre_sorter.auth import require_env


def test_require_env_returns_value_when_set(monkeypatch):
    monkeypatch.setenv("TEST_VAR_XYZ", "hello")
    assert require_env("TEST_VAR_XYZ") == "hello"


def test_require_env_raises_when_missing(monkeypatch):
    monkeypatch.delenv("TEST_VAR_XYZ", raising=False)
    with pytest.raises(RuntimeError, match="TEST_VAR_XYZ"):
        require_env("TEST_VAR_XYZ")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_auth.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'spotify_genre_sorter.auth'`

- [ ] **Step 3: Implement `auth.py`**

Create `spotify_genre_sorter/auth.py`:

```python
import os

from dotenv import load_dotenv
from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth

SCOPES = "user-library-read playlist-read-private playlist-modify-private playlist-modify-public"
REDIRECT_URI = "http://127.0.0.1:8888/callback"
CACHE_PATH = ".cache-spotify-genre-sorter"


def require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable {name}. "
            f"Copy .env.example to .env and fill in your Spotify app credentials."
        )
    return value


def get_spotify_client() -> Spotify:
    load_dotenv()
    client_id = require_env("SPOTIFY_CLIENT_ID")
    client_secret = require_env("SPOTIFY_CLIENT_SECRET")
    auth_manager = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=CACHE_PATH,
    )
    return Spotify(auth_manager=auth_manager)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_auth.py -v
```

Expected: PASS (2 tests). `get_spotify_client()` itself isn't unit tested — it requires a real browser OAuth round trip and is covered by the Task 6 manual end-to-end run.

- [ ] **Step 5: Commit**

```bash
git add spotify_genre_sorter/auth.py tests/test_auth.py
git commit -m "feat: add Spotify OAuth client setup"
```

---

### Task 3: Liked-songs and artist-genre fetching

**Files:**
- Create: `spotify_genre_sorter/liked_songs.py`
- Test: `tests/test_liked_songs.py`

**Interfaces:**
- Consumes: nothing from earlier tasks (only takes a `spotipy.Spotify`-shaped client)
- Produces: `TrackInfo` dataclass with fields `track_id: str, uri: str, name: str, primary_artist_id: str | None`; `fetch_liked_tracks(sp) -> list[TrackInfo]`; `fetch_artist_genres(sp, artist_ids: list[str]) -> dict[str, list[str]]`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_liked_songs.py`:

```python
from spotify_genre_sorter.liked_songs import TrackInfo, fetch_artist_genres, fetch_liked_tracks


class FakeSpotifyPaged:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def current_user_saved_tracks(self, limit, offset):
        self.calls.append(offset)
        index = offset // limit
        if index >= len(self.pages):
            return {"items": [], "next": None}
        return self.pages[index]


def make_saved_track(track_id, artist_id):
    return {
        "track": {
            "id": track_id,
            "uri": f"spotify:track:{track_id}",
            "name": f"Track {track_id}",
            "artists": [{"id": artist_id, "name": "Artist"}],
        }
    }


def test_fetch_liked_tracks_paginates_until_next_is_none():
    page1 = {"items": [make_saved_track("t1", "a1"), make_saved_track("t2", "a1")], "next": "has-more"}
    page2 = {"items": [make_saved_track("t3", "a2")], "next": None}
    sp = FakeSpotifyPaged([page1, page2])

    tracks = fetch_liked_tracks(sp)

    assert [t.track_id for t in tracks] == ["t1", "t2", "t3"]
    assert tracks[0] == TrackInfo(track_id="t1", uri="spotify:track:t1", name="Track t1", primary_artist_id="a1")


def test_fetch_liked_tracks_stops_on_empty_items():
    sp = FakeSpotifyPaged([{"items": [], "next": None}])
    assert fetch_liked_tracks(sp) == []


def test_fetch_liked_tracks_handles_track_with_no_artists():
    track = {"track": {"id": "t1", "uri": "spotify:track:t1", "name": "No Artist", "artists": []}}
    sp = FakeSpotifyPaged([{"items": [track], "next": None}])

    tracks = fetch_liked_tracks(sp)

    assert tracks[0].primary_artist_id is None


class FakeSpotifyArtists:
    def __init__(self, artists_by_id):
        self.artists_by_id = artists_by_id
        self.calls = []

    def artists(self, ids):
        self.calls.append(list(ids))
        return {"artists": [self.artists_by_id.get(i) for i in ids]}


def test_fetch_artist_genres_batches_in_groups_of_50():
    artists_by_id = {f"a{i}": {"id": f"a{i}", "genres": ["rock"]} for i in range(60)}
    sp = FakeSpotifyArtists(artists_by_id)

    result = fetch_artist_genres(sp, list(artists_by_id.keys()))

    assert len(sp.calls) == 2
    assert len(sp.calls[0]) == 50
    assert len(sp.calls[1]) == 10
    assert result["a0"] == ["rock"]


def test_fetch_artist_genres_dedupes_and_skips_none_ids():
    sp = FakeSpotifyArtists({"a1": {"id": "a1", "genres": ["pop"]}})

    result = fetch_artist_genres(sp, ["a1", "a1", None])

    assert sp.calls == [["a1"]]
    assert result == {"a1": ["pop"]}
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_liked_songs.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'spotify_genre_sorter.liked_songs'`

- [ ] **Step 3: Implement `liked_songs.py`**

Create `spotify_genre_sorter/liked_songs.py`:

```python
from dataclasses import dataclass


@dataclass
class TrackInfo:
    track_id: str
    uri: str
    name: str
    primary_artist_id: str | None


def fetch_liked_tracks(sp) -> list[TrackInfo]:
    tracks: list[TrackInfo] = []
    offset = 0
    limit = 50
    while True:
        page = sp.current_user_saved_tracks(limit=limit, offset=offset)
        items = page["items"]
        if not items:
            break
        for item in items:
            track = item["track"]
            artists = track.get("artists") or []
            primary_artist_id = artists[0]["id"] if artists else None
            tracks.append(
                TrackInfo(
                    track_id=track["id"],
                    uri=track["uri"],
                    name=track["name"],
                    primary_artist_id=primary_artist_id,
                )
            )
        if page.get("next") is None:
            break
        offset += limit
    return tracks


def fetch_artist_genres(sp, artist_ids: list[str]) -> dict[str, list[str]]:
    genres_by_artist: dict[str, list[str]] = {}
    unique_ids = list(dict.fromkeys(aid for aid in artist_ids if aid))
    for i in range(0, len(unique_ids), 50):
        batch = unique_ids[i : i + 50]
        response = sp.artists(batch)
        for artist in response["artists"]:
            if artist:
                genres_by_artist[artist["id"]] = artist.get("genres") or []
    return genres_by_artist
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_liked_songs.py -v
```

Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add spotify_genre_sorter/liked_songs.py tests/test_liked_songs.py
git commit -m "feat: fetch liked tracks and batch artist genre lookups"
```

---

### Task 4: Playlist find/create/sync

**Files:**
- Create: `spotify_genre_sorter/playlists.py`
- Test: `tests/test_playlists.py`

**Interfaces:**
- Consumes: nothing from earlier tasks (only takes a `spotipy.Spotify`-shaped client)
- Produces: `find_or_create_playlist(sp, user_id: str, name: str) -> str`; `get_playlist_track_uris(sp, playlist_id: str) -> set[str]`; `add_missing_tracks(sp, playlist_id: str, existing_uris: set[str], target_uris: list[str]) -> int`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_playlists.py`:

```python
from spotify_genre_sorter.playlists import add_missing_tracks, find_or_create_playlist, get_playlist_track_uris


class FakePlaylistsClient:
    def __init__(self, playlists, items_by_playlist=None):
        self.playlists = playlists
        self.created = []
        self.items_by_playlist = items_by_playlist or {}
        self.added_batches = []

    def current_user_playlists(self, limit, offset):
        if offset == 0:
            return {"items": self.playlists, "next": None}
        return {"items": [], "next": None}

    def user_playlist_create(self, user_id, name, public):
        new_id = f"created-{name}"
        self.created.append((user_id, name, public))
        return {"id": new_id}

    def playlist_items(self, playlist_id, limit, offset, fields):
        if offset == 0:
            return self.items_by_playlist.get(playlist_id, {"items": [], "next": None})
        return {"items": [], "next": None}

    def playlist_add_items(self, playlist_id, uris):
        self.added_batches.append((playlist_id, list(uris)))


def test_find_or_create_playlist_returns_existing_match():
    sp = FakePlaylistsClient([{"id": "p1", "name": "Genre: Rock", "owner": {"id": "user1"}}])

    playlist_id = find_or_create_playlist(sp, "user1", "Genre: Rock")

    assert playlist_id == "p1"
    assert sp.created == []


def test_find_or_create_playlist_creates_when_missing():
    sp = FakePlaylistsClient([])

    playlist_id = find_or_create_playlist(sp, "user1", "Genre: Pop")

    assert playlist_id == "created-Genre: Pop"
    assert sp.created == [("user1", "Genre: Pop", False)]


def test_get_playlist_track_uris_collects_uris():
    items_by_playlist = {
        "p1": {
            "items": [
                {"track": {"uri": "spotify:track:t1"}},
                {"track": {"uri": "spotify:track:t2"}},
            ],
            "next": None,
        }
    }
    sp = FakePlaylistsClient([], items_by_playlist)

    assert get_playlist_track_uris(sp, "p1") == {"spotify:track:t1", "spotify:track:t2"}


def test_add_missing_tracks_skips_existing_and_batches_by_100():
    sp = FakePlaylistsClient([])
    target = [f"spotify:track:t{i}" for i in range(120)]
    existing = {"spotify:track:t0"}

    added = add_missing_tracks(sp, "p1", existing, target)

    assert added == 119
    assert len(sp.added_batches) == 2
    assert len(sp.added_batches[0][1]) == 100
    assert len(sp.added_batches[1][1]) == 19
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_playlists.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'spotify_genre_sorter.playlists'`

- [ ] **Step 3: Implement `playlists.py`**

Create `spotify_genre_sorter/playlists.py`:

```python
def find_or_create_playlist(sp, user_id: str, name: str) -> str:
    offset = 0
    limit = 50
    while True:
        page = sp.current_user_playlists(limit=limit, offset=offset)
        for playlist in page["items"]:
            if playlist["name"] == name and playlist["owner"]["id"] == user_id:
                return playlist["id"]
        if page.get("next") is None:
            break
        offset += limit
    created = sp.user_playlist_create(user_id, name, public=False)
    return created["id"]


def get_playlist_track_uris(sp, playlist_id: str) -> set[str]:
    uris: set[str] = set()
    offset = 0
    limit = 100
    while True:
        page = sp.playlist_items(playlist_id, limit=limit, offset=offset, fields="items.track.uri,next")
        for item in page["items"]:
            track = item.get("track")
            if track and track.get("uri"):
                uris.add(track["uri"])
        if page.get("next") is None:
            break
        offset += limit
    return uris


def add_missing_tracks(sp, playlist_id: str, existing_uris: set[str], target_uris: list[str]) -> int:
    missing = [uri for uri in target_uris if uri not in existing_uris]
    added = 0
    for i in range(0, len(missing), 100):
        batch = missing[i : i + 100]
        sp.playlist_add_items(playlist_id, batch)
        added += len(batch)
    return added
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_playlists.py -v
```

Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add spotify_genre_sorter/playlists.py tests/test_playlists.py
git commit -m "feat: find-or-create genre playlists and add missing tracks idempotently"
```

---

### Task 5: Orchestration + CLI

**Files:**
- Create: `spotify_genre_sorter/sync.py`
- Create: `spotify_genre_sorter/cli.py`
- Create: `spotify_genre_sorter/__main__.py`
- Test: `tests/test_sync.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `load_genre_map`, `match_category` from `genres.py` (Task 1); `TrackInfo`, `fetch_liked_tracks`, `fetch_artist_genres` from `liked_songs.py` (Task 3); `find_or_create_playlist`, `get_playlist_track_uris`, `add_missing_tracks` from `playlists.py` (Task 4); `get_spotify_client` from `auth.py` (Task 2)
- Produces: `GENRE_MAP_PATH_DEFAULT: str`; `run(sp, genre_map_path: str = GENRE_MAP_PATH_DEFAULT) -> dict[str, int]` (keys are category names plus `"skipped"`); `main() -> None` in `cli.py`

- [ ] **Step 1: Write the failing sync tests**

Create `tests/test_sync.py`:

```python
import yaml

from spotify_genre_sorter.sync import run


class FakeSpotifyFull:
    def __init__(self, saved_tracks_items, artists_by_id, playlists=None):
        self.saved_tracks_items = saved_tracks_items
        self.artists_by_id = artists_by_id
        self.playlists = playlists or []
        self.created = []
        self.added_batches = []

    def current_user_saved_tracks(self, limit, offset):
        if offset == 0:
            return {"items": self.saved_tracks_items, "next": None}
        return {"items": [], "next": None}

    def artists(self, ids):
        return {"artists": [self.artists_by_id.get(i) for i in ids]}

    def me(self):
        return {"id": "user1"}

    def current_user_playlists(self, limit, offset):
        if offset == 0:
            return {"items": self.playlists, "next": None}
        return {"items": [], "next": None}

    def user_playlist_create(self, user_id, name, public):
        new_id = f"created-{name}"
        self.created.append(name)
        return {"id": new_id}

    def playlist_items(self, playlist_id, limit, offset, fields):
        return {"items": [], "next": None}

    def playlist_add_items(self, playlist_id, uris):
        self.added_batches.append((playlist_id, list(uris)))


def make_saved_track(track_id, artist_id):
    return {
        "track": {
            "id": track_id,
            "uri": f"spotify:track:{track_id}",
            "name": track_id,
            "artists": [{"id": artist_id}],
        }
    }


def test_run_groups_by_category_and_adds_new_tracks(tmp_path):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"], "Pop": ["pop"]}), encoding="utf-8")

    sp = FakeSpotifyFull(
        saved_tracks_items=[make_saved_track("t1", "radiohead"), make_saved_track("t2", "some-pop-artist")],
        artists_by_id={
            "radiohead": {"id": "radiohead", "genres": ["alternative rock"]},
            "some-pop-artist": {"id": "some-pop-artist", "genres": ["dance pop"]},
        },
    )

    summary = run(sp, genre_map_path=str(genre_map_path))

    assert summary["Rock"] == 1
    assert summary["Pop"] == 1
    assert summary["skipped"] == 0
    assert set(sp.created) == {"Genre: Rock", "Genre: Pop"}
    assert ("created-Genre: Rock", ["spotify:track:t1"]) in sp.added_batches
    assert ("created-Genre: Pop", ["spotify:track:t2"]) in sp.added_batches


def test_run_counts_tracks_with_no_artist_as_skipped(tmp_path):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"]}), encoding="utf-8")
    track = {"track": {"id": "t1", "uri": "spotify:track:t1", "name": "t1", "artists": []}}
    sp = FakeSpotifyFull(saved_tracks_items=[track], artists_by_id={})

    summary = run(sp, genre_map_path=str(genre_map_path))

    assert summary["skipped"] == 1
```

- [ ] **Step 2: Run sync tests to verify they fail**

```bash
pytest tests/test_sync.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'spotify_genre_sorter.sync'`

- [ ] **Step 3: Implement `sync.py`**

Create `spotify_genre_sorter/sync.py`:

```python
from spotify_genre_sorter.genres import load_genre_map, match_category
from spotify_genre_sorter.liked_songs import fetch_artist_genres, fetch_liked_tracks
from spotify_genre_sorter.playlists import add_missing_tracks, find_or_create_playlist, get_playlist_track_uris

GENRE_MAP_PATH_DEFAULT = "genre_map.yaml"


def run(sp, genre_map_path: str = GENRE_MAP_PATH_DEFAULT) -> dict:
    genre_map = load_genre_map(genre_map_path)
    tracks = fetch_liked_tracks(sp)
    artist_ids = [t.primary_artist_id for t in tracks if t.primary_artist_id]
    genres_by_artist = fetch_artist_genres(sp, artist_ids)

    uris_by_category: dict[str, list[str]] = {}
    skipped = 0
    for track in tracks:
        if track.primary_artist_id is None:
            skipped += 1
            continue
        artist_genres = genres_by_artist.get(track.primary_artist_id, [])
        category = match_category(artist_genres, genre_map)
        uris_by_category.setdefault(category, []).append(track.uri)

    user_id = sp.me()["id"]
    summary: dict = {"skipped": skipped}
    for category, uris in uris_by_category.items():
        playlist_name = f"Genre: {category}"
        playlist_id = find_or_create_playlist(sp, user_id, playlist_name)
        existing_uris = get_playlist_track_uris(sp, playlist_id)
        added = add_missing_tracks(sp, playlist_id, existing_uris, uris)
        summary[category] = added
    return summary
```

- [ ] **Step 4: Run sync tests to verify they pass**

```bash
pytest tests/test_sync.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 5: Write the failing CLI test**

Create `tests/test_cli.py`:

```python
from spotify_genre_sorter import cli


def test_main_prints_summary(monkeypatch, capsys):
    monkeypatch.setattr(cli, "get_spotify_client", lambda: object())
    monkeypatch.setattr(cli, "run", lambda sp, genre_map_path: {"Rock": 3, "Pop": 1, "skipped": 2})
    monkeypatch.setattr("sys.argv", ["prog"])

    cli.main()

    out = capsys.readouterr().out
    assert "Rock: 3 new track(s) added" in out
    assert "Pop: 1 new track(s) added" in out
    assert "Skipped (no artist data): 2" in out
```

- [ ] **Step 6: Run CLI test to verify it fails**

```bash
pytest tests/test_cli.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'spotify_genre_sorter.cli'`

- [ ] **Step 7: Implement `cli.py` and `__main__.py`**

Create `spotify_genre_sorter/cli.py`:

```python
import argparse

from spotify_genre_sorter.auth import get_spotify_client
from spotify_genre_sorter.sync import GENRE_MAP_PATH_DEFAULT, run


def main() -> None:
    parser = argparse.ArgumentParser(description="Sort Spotify Liked Songs into genre playlists.")
    parser.add_argument("--genre-map", default=GENRE_MAP_PATH_DEFAULT, help="Path to genre_map.yaml")
    args = parser.parse_args()

    sp = get_spotify_client()
    summary = run(sp, genre_map_path=args.genre_map)

    print("Sync complete:")
    for category, count in summary.items():
        if category == "skipped":
            continue
        print(f"  {category}: {count} new track(s) added")
    if summary.get("skipped"):
        print(f"  Skipped (no artist data): {summary['skipped']}")


if __name__ == "__main__":
    main()
```

Create `spotify_genre_sorter/__main__.py`:

```python
from spotify_genre_sorter.cli import main

if __name__ == "__main__":
    main()
```

- [ ] **Step 8: Run CLI test to verify it passes**

```bash
pytest tests/test_cli.py -v
```

Expected: PASS (1 test)

- [ ] **Step 9: Run the full test suite**

```bash
pytest -v
```

Expected: PASS (all tests across all modules)

- [ ] **Step 10: Commit**

```bash
git add spotify_genre_sorter/sync.py spotify_genre_sorter/cli.py spotify_genre_sorter/__main__.py tests/test_sync.py tests/test_cli.py
git commit -m "feat: orchestrate genre sync and add CLI entry point"
```

---

### Task 6: README, manual end-to-end run, and GitHub publish

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write `README.md`**

Create `README.md`:

```markdown
# Spotify Genre Sorter

Sorts your Spotify Liked Songs into broad-genre playlists (Rock, Pop,
Rap/Hip-Hop, Türkçe, ...) based on each track's primary artist genre tags.
Safe to re-run — only adds tracks that aren't already in the target
playlist, never touches Liked Songs.

## Setup

1. Create an app at the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. In the app settings, add this exact Redirect URI: `http://127.0.0.1:8888/callback`
3. Copy `.env.example` to `.env` and fill in your app's Client ID and Client Secret.
4. Create a virtualenv and install dependencies:

   ```bash
   py -m venv .venv                     # Windows Git Bash: python launcher, not `python`
   source .venv/Scripts/activate
   pip install -r requirements.txt
   ```

## Usage

```bash
python -m spotify_genre_sorter
```

The first run opens a browser to authorize the app; the token is then
cached in `.cache-spotify-genre-sorter` so future runs don't need a
browser login.

Edit `genre_map.yaml` to change which keywords map to which category, or
add new categories. Order matters — the first category whose keyword list
matches one of the artist's genre tags wins.

Run the test suite with:

```bash
pytest -v
```
```

- [ ] **Step 2: Manual end-to-end verification**

Run `python -m spotify_genre_sorter`, complete the browser OAuth prompt, and confirm in the printed summary and on open.spotify.com that:
- New `Genre: <Category>` playlists were created (private).
- Radiohead / Linkin Park / Twenty One Pilots (or whichever of those are in your library) landed in the same `Genre: Rock` playlist.
- Running it a second time immediately after reports 0 newly added tracks for every category (idempotency check).

- [ ] **Step 3: Commit the README**

```bash
git add README.md
git commit -m "docs: add setup and usage instructions"
```

- [ ] **Step 4: Create the GitHub repo and push**

```bash
gh repo create hazimalperata/spotify-genre-sorter --public --source=. --remote=origin
git push -u origin master
```

- [ ] **Step 5: Verify the push**

```bash
gh repo view hazimalperata/spotify-genre-sorter --web
```

Confirm the repo is visible under the `hazimalperata` account and marked public.
