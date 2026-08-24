from spotify_genre_sorter.genres import load_genre_map, match_category
from spotify_genre_sorter.lastfm import fetch_artist_genres
from spotify_genre_sorter.liked_songs import fetch_liked_tracks
from spotify_genre_sorter.playlist_names import load_playlist_names, resolve_playlist_name
from spotify_genre_sorter.playlists import add_missing_tracks, find_or_create_playlist, get_playlist_track_uris

GENRE_MAP_PATH_DEFAULT = "genre_map.yaml"
PLAYLIST_NAMES_PATH_DEFAULT = "playlist_names.yaml"


def run(sp, lastfm_api_key: str, genre_map_path: str = GENRE_MAP_PATH_DEFAULT, playlist_names_path: str = PLAYLIST_NAMES_PATH_DEFAULT) -> dict:
    genre_map = load_genre_map(genre_map_path)
    playlist_names = load_playlist_names(playlist_names_path)
    tracks = fetch_liked_tracks(sp)
    artist_names = [t.primary_artist_name for t in tracks if t.primary_artist_name]
    genres_by_artist = fetch_artist_genres(artist_names, lastfm_api_key)

    uris_by_category: dict[str, list[str]] = {}
    skipped = 0
    for track in tracks:
        if track.primary_artist_name is None:
            skipped += 1
            continue
        artist_genres = genres_by_artist.get(track.primary_artist_name, [])
        category = match_category(artist_genres, genre_map)
        uris_by_category.setdefault(category, []).append(track.uri)

    user_id = sp.me()["id"]
    summary: dict = {"skipped": skipped}
    for category, uris in uris_by_category.items():
        playlist_name = resolve_playlist_name(category, playlist_names)
        playlist_id = find_or_create_playlist(sp, user_id, playlist_name)
        existing_uris = get_playlist_track_uris(sp, playlist_id)
        added = add_missing_tracks(sp, playlist_id, existing_uris, uris)
        summary[category] = added
    return summary
