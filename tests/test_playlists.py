from spotify_genre_sorter.playlists import add_missing_tracks, find_or_create_playlist, get_playlist_track_uris


class FakePlaylistsClient:
    def __init__(self, playlists, items_by_playlist=None):
        self.playlists = playlists
        self.created = []
        self.items_by_playlist = items_by_playlist or {}
        self.added_batches = []

    def current_user_playlists(self, limit, offset):
        if offset == 0:
            return {"items": self.playlists, "next": None}
        return {"items": [], "next": None}

    def current_user_playlist_create(self, name, public):
        new_id = f"created-{name}"
        self.created.append((name, public))
        return {"id": new_id}

    def playlist_items(self, playlist_id, limit, offset, fields):
        if offset == 0:
            return self.items_by_playlist.get(playlist_id, {"items": [], "next": None})
        return {"items": [], "next": None}

    def playlist_add_items(self, playlist_id, uris):
        self.added_batches.append((playlist_id, list(uris)))


def test_find_or_create_playlist_returns_existing_match():
    sp = FakePlaylistsClient([{"id": "p1", "name": "Genre: Rock", "owner": {"id": "user1"}}])

    playlist_id = find_or_create_playlist(sp, "user1", "Genre: Rock")

    assert playlist_id == "p1"
    assert sp.created == []


def test_find_or_create_playlist_creates_when_missing():
    sp = FakePlaylistsClient([])

    playlist_id = find_or_create_playlist(sp, "user1", "Genre: Pop")

    assert playlist_id == "created-Genre: Pop"
    assert sp.created == [("Genre: Pop", True)]


def test_get_playlist_track_uris_collects_uris():
    items_by_playlist = {
        "p1": {
            "items": [
                {"track": {"uri": "spotify:track:t1"}},
                {"track": {"uri": "spotify:track:t2"}},
            ],
            "next": None,
        }
    }
    sp = FakePlaylistsClient([], items_by_playlist)

    assert get_playlist_track_uris(sp, "p1") == {"spotify:track:t1", "spotify:track:t2"}


def test_add_missing_tracks_skips_existing_and_batches_by_100():
    sp = FakePlaylistsClient([])
    target = [f"spotify:track:t{i}" for i in range(120)]
    existing = {"spotify:track:t0"}

    added = add_missing_tracks(sp, "p1", existing, target)

    assert added == 119
    assert len(sp.added_batches) == 2
    assert len(sp.added_batches[0][1]) == 100
    assert len(sp.added_batches[1][1]) == 19


def test_find_or_create_playlist_does_not_match_different_owner():
    sp = FakePlaylistsClient([{"id": "p1", "name": "Genre: Rock", "owner": {"id": "user2"}}])

    playlist_id = find_or_create_playlist(sp, "user1", "Genre: Rock")

    assert playlist_id == "created-Genre: Rock"
    assert sp.created == [("Genre: Rock", True)]


def test_add_missing_tracks_returns_zero_when_all_tracks_exist():
    sp = FakePlaylistsClient([])
    target = [f"spotify:track:t{i}" for i in range(5)]
    existing = {f"spotify:track:t{i}" for i in range(5)}

    added = add_missing_tracks(sp, "p1", existing, target)

    assert added == 0
    assert sp.added_batches == []


def test_get_playlist_track_uris_reads_renamed_item_key():
    # Spotify's Feb 2026 API returns `item`; `track` is deprecated.
    items_by_playlist = {
        "p1": {
            "items": [
                {"item": {"uri": "spotify:track:t1"}},
                {"item": None},
                {"track": {"uri": "spotify:track:t2"}},
            ],
            "next": None,
        }
    }
    sp = FakePlaylistsClient([], items_by_playlist)

    assert get_playlist_track_uris(sp, "p1") == {"spotify:track:t1", "spotify:track:t2"}
