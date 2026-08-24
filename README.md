# Spotify Genre Sorter

Sorts your Spotify Liked Songs into genre playlists based on each track's
primary artist's Last.fm tags. Safe to re-run — only adds tracks that
aren't already in the target playlist, never touches Liked Songs.

Playlists are created **public** and titled from `playlist_names.yaml`
(colloquial Turkish names, e.g. "Komşu Rahatsız Eden" for Rock, "Yaşama
İsteği" for Pop) rather than the raw category names — `genre_map.yaml`'s
keys (`Rock`, `Pop`, ...) are just internal grouping labels used to match
artist tags; they're never shown in Spotify.

## Setup

1. Create an app at the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. In the app settings, add this exact Redirect URI: `http://127.0.0.1:8888/callback`
3. Copy `.env.example` to `.env`.
4. Fill in `.env`:
   - `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` — from the app you just created.
   - `LASTFM_API_KEY` — get a free key at https://www.last.fm/api/account/create
     (any description works, no callback URL needed).
5. Create a virtualenv and install dependencies:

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

Optional flags:

- `--genre-map PATH` — use a different genre map file (default `genre_map.yaml`).
- `--playlist-names PATH` — use a different playlist-names file (default `playlist_names.yaml`).

Edit `genre_map.yaml` to change which artist-tag keywords map to which
category, or add new categories. Order matters — the first category whose
keyword list matches one of the artist's genre tags wins. Edit
`playlist_names.yaml` to change the actual playlist title shown in Spotify
for each category; a category missing from that file just falls back to
its raw category name.

Artist genre tags are fetched from Last.fm and cached in
`.lastfm-genre-cache.json` so re-runs are fast — delete that file if you
want every artist re-looked-up (e.g. after Last.fm's tags for an artist
have changed).

Run the test suite with:

```bash
pytest -v
```
