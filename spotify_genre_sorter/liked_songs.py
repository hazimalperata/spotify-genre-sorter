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
