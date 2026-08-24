from spotify_genre_sorter.liked_songs import TrackInfo, fetch_artist_genres, fetch_liked_tracks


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


def make_saved_track(track_id, artist_id):
    return {
        "track": {
            "id": track_id,
            "uri": f"spotify:track:{track_id}",
            "name": f"Track {track_id}",
            "artists": [{"id": artist_id, "name": "Artist"}],
        }
    }


def test_fetch_liked_tracks_paginates_until_next_is_none():
    page1 = {"items": [make_saved_track("t1", "a1"), make_saved_track("t2", "a1")], "next": "has-more"}
    page2 = {"items": [make_saved_track("t3", "a2")], "next": None}
    sp = FakeSpotifyPaged([page1, page2])

    tracks = fetch_liked_tracks(sp)

    assert [t.track_id for t in tracks] == ["t1", "t2", "t3"]
    assert tracks[0] == TrackInfo(track_id="t1", uri="spotify:track:t1", name="Track t1", primary_artist_id="a1")


def test_fetch_liked_tracks_stops_on_empty_items():
    sp = FakeSpotifyPaged([{"items": [], "next": None}])
    assert fetch_liked_tracks(sp) == []


def test_fetch_liked_tracks_handles_track_with_no_artists():
    track = {"track": {"id": "t1", "uri": "spotify:track:t1", "name": "No Artist", "artists": []}}
    sp = FakeSpotifyPaged([{"items": [track], "next": None}])

    tracks = fetch_liked_tracks(sp)

    assert tracks[0].primary_artist_id is None


class FakeSpotifyArtists:
    def __init__(self, artists_by_id):
        self.artists_by_id = artists_by_id
        self.calls = []

    def artists(self, ids):
        self.calls.append(list(ids))
        return {"artists": [self.artists_by_id.get(i) for i in ids]}


def test_fetch_artist_genres_batches_in_groups_of_50():
    artists_by_id = {f"a{i}": {"id": f"a{i}", "genres": ["rock"]} for i in range(60)}
    sp = FakeSpotifyArtists(artists_by_id)

    result = fetch_artist_genres(sp, list(artists_by_id.keys()))

    assert len(sp.calls) == 2
    assert len(sp.calls[0]) == 50
    assert len(sp.calls[1]) == 10
    assert result["a0"] == ["rock"]


def test_fetch_artist_genres_dedupes_and_skips_none_ids():
    sp = FakeSpotifyArtists({"a1": {"id": "a1", "genres": ["pop"]}})

    result = fetch_artist_genres(sp, ["a1", "a1", None])

    assert sp.calls == [["a1"]]
    assert result == {"a1": ["pop"]}
