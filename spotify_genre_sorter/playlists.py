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
    created = sp.current_user_playlist_create(name, public=True)
    return created["id"]


def get_playlist_track_uris(sp, playlist_id: str) -> set[str]:
    uris: set[str] = set()
    offset = 0
    limit = 100
    while True:
        page = sp.playlist_items(playlist_id, limit=limit, offset=offset, fields="items(item(uri),track(uri)),next")
        for item in page["items"]:
            # Spotify renamed `track` to `item` (Feb 2026); `track` is deprecated.
            track = item.get("item") or item.get("track")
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
