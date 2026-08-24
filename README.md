# Spotify Genre Sorter

Sorts your Spotify Liked Songs into broad-genre playlists (Rock, Pop,
Rap/Hip-Hop, Türkçe, ...) based on each track's primary artist genre tags.
Safe to re-run — only adds tracks that aren't already in the target
playlist, never touches Liked Songs.

## Setup

1. Create an app at the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. In the app settings, add this exact Redirect URI: `http://127.0.0.1:8888/callback`
3. Get a free Last.fm API key at https://www.last.fm/api/account/create (any
   description works, no callback URL needed), then add it to `.env` as
   `LASTFM_API_KEY` alongside the Spotify credentials.
4. Copy `.env.example` to `.env` and fill in your app's Client ID and Client Secret.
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

Edit `genre_map.yaml` to change which keywords map to which category, or
add new categories. Order matters — the first category whose keyword list
matches one of the artist's genre tags wins.

Run the test suite with:

```bash
pytest -v
```
