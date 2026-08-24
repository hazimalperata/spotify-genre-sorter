# Spotify Genre Sorter — Design

## Problem

The user has a large, unsorted "Liked Songs" library on Spotify and wants it
automatically organized into a small number of broad-genre playlists (e.g.
Rock, Pop, Rap/Hip-Hop, Türkçe) so the library becomes browsable. No existing
Spotify MCP server or off-the-shelf tool provides this specific behavior, so
we are building a small standalone tool.

## Goals

- Read the user's Liked Songs library.
- Classify each track into one broad genre category, based on its primary
  artist's Spotify genre tags.
- Create (or reuse) one playlist per category and add tracks that aren't
  already in it.
- Be safely re-runnable: running it again after liking new songs only adds
  the new tracks, never creates duplicates, never touches Liked Songs itself.
- Let the user tune the genre→category mapping without touching code.

## Non-goals

- No mood/audio-feature based sorting (tempo, energy, valence) — genre only,
  per user decision.
- No scheduling/daemon mode — this is a manually re-run CLI tool.
- No removal/cleanup of tracks from category playlists (additive only).
- No web UI.

## Approach

A local Python CLI script (`spotipy` for the Spotify Web API), run manually
by the user whenever they want to re-sort. Rejected alternatives:

- **3rd-party services (Exportify/Soundiiz)** — don't support custom
  genre-bucket logic.
- **Web app / hosted service** — unnecessary operational overhead for a
  single-user personal tool.
- **Scheduled/daemon automation** — user explicitly wants a script they
  re-run by hand, not a background service.

## Architecture

```
spotify_genre_sorter/
  __init__.py
  auth.py          # SpotifyOAuth setup, token cache
  genres.py        # genre-string -> category matching logic
  liked_songs.py   # fetch liked tracks + their artists' genres (paginated)
  playlists.py     # find-or-create category playlists, dedup add
  sync.py          # orchestrates the run, prints summary
  cli.py           # entry point (argparse), calls sync.run()
genre_map.yaml     # user-editable category -> keyword list
.env.example       # SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET placeholders
tests/
  test_genres.py   # unit tests for keyword matching against fixture genre lists
README.md          # setup steps (Spotify Dev App, .env, run instructions)
```

### Data flow

1. `auth.py` obtains an OAuth token (scopes: `user-library-read`,
   `playlist-read-private`, `playlist-modify-private`,
   `playlist-modify-public`) via `SpotifyOAuth`, caching it to
   `.cache-spotify-genre-sorter` locally so re-runs don't need a browser
   login each time.
2. `liked_songs.py` pages through `GET /me/tracks` (50 per page) to collect
   every liked track's id, uri, and primary artist id.
3. It batch-fetches artist genre tags via `GET /artists?ids=...` (50 artist
   ids per call) to avoid one request per track.
4. `genres.py` loads `genre_map.yaml` (category → list of keyword
   substrings) and, for each track, checks the primary artist's genre tags
   against each category's keywords in file order; first match wins. No
   match → `Other`.
5. `playlists.py`, for each non-empty category: finds an existing playlist
   owned by the user with a matching name (`Genre: Rock`, etc.) or creates
   one (private by default); fetches its current track uris; adds only the
   uris not already present, in batches of 100 (`playlist_add_items` limit).
6. `sync.py` prints a summary: tracks added per category, and how many
   tracks fell into `Other` (so the user can refine `genre_map.yaml`).

### Default `genre_map.yaml` categories

Rock, Pop, Rap/Hip-Hop, Electronic, Türkçe, R&B/Soul, Jazz,
Klasik/Enstrümantal, Country/Folk, Other (catch-all, not user-editable).
Rock's keyword list includes `rock`, `metal`, `punk`, `grunge`, `emo` so
artists tagged with varied rock-family genres (e.g. Radiohead: "alternative
rock", Linkin Park: "nu metal", Twenty One Pilots: "modern rock") land in
the same playlist.

### Idempotency / re-run safety

- Playlists are matched by exact name, not recreated.
- Track membership is checked live against the playlist before adding
  (no separate local state file to go stale) — the playlist itself is the
  source of truth for "already sorted."

### Error handling

- `spotipy` retries on HTTP 429 (rate limit) automatically via its built-in
  `Retry` config — no custom handling needed.
- Artists with an empty genre list → track falls into `Other`.
- Track with no artist data (rare/local files) → skipped, counted separately
  in the summary.

### Setup (one-time, done by the user)

1. Create an app at https://developer.spotify.com/dashboard.
2. Set Redirect URI to `http://127.0.0.1:8888/callback` (Spotify requires an
   explicit loopback IP, not `localhost`).
3. Copy Client ID/Secret into `.env` (from `.env.example`).
4. `pip install -r requirements.txt`, then `python -m spotify_genre_sorter`.

### Testing

- Unit tests for `genres.py`'s keyword-matching against a fixture list of
  real-world genre strings (including the Radiohead/Linkin Park/Twenty One
  Pilots case) — no network calls.
- Manual end-to-end run against the user's real account is the acceptance
  test (no automated Spotify API test double planned; not worth the
  complexity for a personal single-user tool).

### Repo / distribution

- New git repo at `~/PycharmProjects/spotify-genre-sorter`.
- Pushed to GitHub under the `hazimalperata` account (already authenticated
  via `gh`), private by default unless the user says otherwise.
- `.env` and `.cache-spotify-genre-sorter` are gitignored (secrets/tokens).
