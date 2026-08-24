import argparse

from dotenv import load_dotenv

from spotify_genre_sorter.auth import get_spotify_client, require_env
from spotify_genre_sorter.sync import GENRE_MAP_PATH_DEFAULT, PLAYLIST_NAMES_PATH_DEFAULT, run


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Sort Spotify Liked Songs into genre playlists.")
    parser.add_argument("--genre-map", default=GENRE_MAP_PATH_DEFAULT, help="Path to genre_map.yaml")
    parser.add_argument("--playlist-names", default=PLAYLIST_NAMES_PATH_DEFAULT, help="Path to playlist_names.yaml")
    args = parser.parse_args()

    lastfm_api_key = require_env("LASTFM_API_KEY")
    sp = get_spotify_client()
    summary = run(sp, lastfm_api_key, genre_map_path=args.genre_map, playlist_names_path=args.playlist_names)

    print("Sync complete:")
    for category, count in summary.items():
        if category == "skipped":
            continue
        print(f"  {category}: {count} new track(s) added")
    if summary.get("skipped"):
        print(f"  Skipped (no artist data): {summary['skipped']}")


if __name__ == "__main__":
    main()
