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

This section describes the original design; see the Amendment sections
below for what actually shipped for genre source, playlist-creation
endpoint, playlist visibility, and playlist naming.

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
  via `gh`), public (per user decision during implementation, superseding the
  private-by-default assumption above).
- `.env` and `.cache-spotify-genre-sorter` are gitignored (secrets/tokens).

## Amendment (2026-08-24): genre source moved to Last.fm

During the manual end-to-end verification of Task 6, `GET /v1/artists`
(Spotify's "get several artists" endpoint, the only source of genre tags in
the original design) returned `403 Forbidden` for every artist tried,
including well-known ones. Investigation confirmed this is not
account-specific: since November 27, 2024, Spotify restricts catalog data
endpoints (artist genres, related artists, audio features, recommendations)
to apps in **Extended Quota Mode**. As of May 2025, Extended Quota Mode is
granted only to applications from established business entities via a
company-email form — it is not obtainable for a personal single-user script,
regardless of app quality or use case. Development Mode (what any personal
app gets) can still read the authenticated user's own data (Liked Songs,
playlists) and write to their own playlists — those endpoints are unaffected
— but it can no longer read Spotify's artist/genre catalog data at all.

This invalidates the original genre data source. Per user decision, genre
tags now come from **Last.fm's `artist.gettoptags` API** instead — a free,
public, user-tag-driven catalog (API key required, but available to
individuals via a two-minute signup, no business-entity requirement). This
replaces Step 3 of the data flow above:

- `spotify_genre_sorter/lastfm.py` (new module) takes the primary artist
  **name** (not Spotify artist ID — Last.fm looks up by name) for each liked
  track and calls `artist.gettoptags`, taking the top 5 returned tags
  (lowercased) as that artist's "genres" for the existing `genres.py`
  matching logic — no change needed to `genres.py` or `genre_map.yaml`,
  since Last.fm's free-text tags (e.g. "alternative rock", "nu metal") are
  the same shape of string the keyword matcher already expects.
- Results are cached to a local `.lastfm-genre-cache.json` (gitignored,
  never expires — a personal library's artists rarely change genre; delete
  the file to force a refresh) so re-runs don't re-hit Last.fm for artists
  already looked up, preserving the "safe/fast to re-run" goal.
- `liked_songs.py`'s `TrackInfo.primary_artist_id` becomes
  `primary_artist_name`; `liked_songs.py` no longer fetches artist data from
  Spotify at all (that responsibility moved entirely to `lastfm.py`).
- `sync.py`'s `run()` gains a required `lastfm_api_key` parameter.
- `.env.example` and `README.md` gain a `LASTFM_API_KEY` setup step (get one
  free at https://www.last.fm/api/account/create).
- `requirements.txt` gains `requests` as a direct dependency (previously
  only a transitive dependency of `spotipy`).

No other part of the design changes: playlist creation/sync, idempotency,
the additive-only rule, and the genre-category set are all unaffected.

## Amendment (2026-08-24, second): playlist creation must use `POST /me/playlists`

Live testing after the Last.fm fix hit a second real-world API compatibility
break: playlist creation returned `403 Forbidden`. Spotify's February 2026
Web API migration deprecated `POST /users/{user_id}/playlists` for
Development Mode apps, with a March 9, 2026 cutoff after which it 403s for
every caller — `spotipy`'s `user_playlist_create(user, name, ...)` calls
exactly that deprecated endpoint. The fix is `sp.current_user_playlist_create(name, public=...)`,
which `spotipy` already provides and which posts to `POST /me/playlists`
(no `user_id` needed). `find_or_create_playlist` still takes `user_id` for
its read-side owner-match check (`current_user_playlists` /
`playlist["owner"]["id"]`, unaffected by this migration) — only the
creation call changes.

## Amendment (2026-08-24, third): playlists are public, not private

The design originally called for private playlists. During live testing this
also surfaced a long-standing Spotify Web API bug (reported since 2018):
sending `public: false` on playlist *creation* is silently ignored — the
playlist is always created public regardless. The initial fix was a
follow-up `playlist_change_details(playlist_id, public=False)` call to
enforce privacy after creation. The user then decided, independently of
that bug, that they actually want the playlists **public** (so friends can
see them, consistent with the public GitHub repo decision) — so the
follow-up call was removed rather than kept, and creation now explicitly
requests `public=True`. Since Spotify's bug only misbehaves on `false`, not
`true`, a single creation call is sufficient; no follow-up call is needed.

## Amendment (2026-08-24, fourth): human-friendly playlist names via `playlist_names.yaml`

The original design named playlists literally as `Genre: <category>` (e.g.
`Genre: Rock`). Per user decision, playlist titles now come from a new
user-editable `playlist_names.yaml` file — a category → display-name
mapping, mirroring the `genre_map.yaml` / `genres.py` pattern:

- `playlist_names.yaml` maps each `genre_map.yaml` category key to a
  colloquial Turkish playlist title (e.g. `Rock: Komşu Rahatsız Eden`,
  `Pop: Yaşama İsteği`, `Other: Spotify Bile Anlamadı`).
- `spotify_genre_sorter/playlist_names.py` (new module) provides
  `load_playlist_names(path)` (parses the YAML) and
  `resolve_playlist_name(category, names)` (looks up the category, falling
  back to the raw category name itself when it's missing from the file).
- `sync.py`'s `run()` gains a `playlist_names_path` parameter (default
  `playlist_names.yaml`, exposed as module constant
  `PLAYLIST_NAMES_PATH_DEFAULT`) and now calls `resolve_playlist_name()` to
  get the actual playlist title passed to `find_or_create_playlist`,
  instead of using the raw category name directly.
- `cli.py` gains a `--playlist-names` flag (default `playlist_names.yaml`)
  mirroring the existing `--genre-map` flag, so both mapping files can be
  overridden from the command line.

No other part of the design changes: the category-matching logic in
`genres.py`/`genre_map.yaml` is unaffected — only the display name shown
in Spotify changed.
