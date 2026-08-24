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
