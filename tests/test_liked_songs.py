from spotify_genre_sorter.liked_songs import TrackInfo, fetch_liked_tracks


class FakeSpotifyPaged:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def current_user_saved_tracks(self, limit, offset):
        self.calls.append(offset)
        index = offset // limit
        if index >= len(self.pages):
            return {"items": [], "next": None}
        return self.pages[index]


def make_saved_track(track_id, artist_name):
    return {
        "track": {
            "id": track_id,
            "uri": f"spotify:track:{track_id}",
            "name": f"Track {track_id}",
            "artists": [{"id": f"artist-{artist_name}", "name": artist_name}],
        }
    }


def test_fetch_liked_tracks_paginates_until_next_is_none():
    page1 = {"items": [make_saved_track("t1", "Radiohead"), make_saved_track("t2", "Radiohead")], "next": "has-more"}
    page2 = {"items": [make_saved_track("t3", "Linkin Park")], "next": None}
    sp = FakeSpotifyPaged([page1, page2])

    tracks = fetch_liked_tracks(sp)

    assert [t.track_id for t in tracks] == ["t1", "t2", "t3"]
    assert tracks[0] == TrackInfo(track_id="t1", uri="spotify:track:t1", name="Track t1", primary_artist_name="Radiohead")


def test_fetch_liked_tracks_stops_on_empty_items():
    sp = FakeSpotifyPaged([{"items": [], "next": None}])
    assert fetch_liked_tracks(sp) == []


def test_fetch_liked_tracks_handles_track_with_no_artists():
    track = {"track": {"id": "t1", "uri": "spotify:track:t1", "name": "No Artist", "artists": []}}
    sp = FakeSpotifyPaged([{"items": [track], "next": None}])

    tracks = fetch_liked_tracks(sp)

    assert tracks[0].primary_artist_name is None


def test_fetch_liked_tracks_skips_null_tracks():
    valid = make_saved_track("t1", "Radiohead")
    sp = FakeSpotifyPaged([{"items": [{"track": None}, valid], "next": None}])

    assert [t.track_id for t in fetch_liked_tracks(sp)] == ["t1"]
