from dataclasses import dataclass


@dataclass
class TrackInfo:
    track_id: str
    uri: str
    name: str
    primary_artist_name: str | None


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
            track = item.get("track")
            if not track or not track.get("uri"):
                continue  # unavailable/removed track (null) cannot be added to a playlist
            artists = track.get("artists") or []
            primary_artist_name = artists[0]["name"] if artists else None
            tracks.append(
                TrackInfo(
                    track_id=track["id"],
                    uri=track["uri"],
                    name=track["name"],
                    primary_artist_name=primary_artist_name,
                )
            )
        if page.get("next") is None:
            break
        offset += limit
    return tracks
