import yaml

from spotify_genre_sorter.sync import run


class FakeSpotifyFull:
    def __init__(self, saved_tracks_items, artists_by_id, playlists=None):
        self.saved_tracks_items = saved_tracks_items
        self.artists_by_id = artists_by_id
        self.playlists = playlists or []
        self.created = []
        self.added_batches = []

    def current_user_saved_tracks(self, limit, offset):
        if offset == 0:
            return {"items": self.saved_tracks_items, "next": None}
        return {"items": [], "next": None}

    def artists(self, ids):
        return {"artists": [self.artists_by_id.get(i) for i in ids]}

    def me(self):
        return {"id": "user1"}

    def current_user_playlists(self, limit, offset):
        if offset == 0:
            return {"items": self.playlists, "next": None}
        return {"items": [], "next": None}

    def user_playlist_create(self, user_id, name, public):
        new_id = f"created-{name}"
        self.created.append(name)
        return {"id": new_id}

    def playlist_items(self, playlist_id, limit, offset, fields):
        return {"items": [], "next": None}

    def playlist_add_items(self, playlist_id, uris):
        self.added_batches.append((playlist_id, list(uris)))


def make_saved_track(track_id, artist_id):
    return {
        "track": {
            "id": track_id,
            "uri": f"spotify:track:{track_id}",
            "name": track_id,
            "artists": [{"id": artist_id}],
        }
    }


def test_run_groups_by_category_and_adds_new_tracks(tmp_path):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"], "Pop": ["pop"]}), encoding="utf-8")

    sp = FakeSpotifyFull(
        saved_tracks_items=[make_saved_track("t1", "radiohead"), make_saved_track("t2", "some-pop-artist")],
        artists_by_id={
            "radiohead": {"id": "radiohead", "genres": ["alternative rock"]},
            "some-pop-artist": {"id": "some-pop-artist", "genres": ["dance pop"]},
        },
    )

    summary = run(sp, genre_map_path=str(genre_map_path))

    assert summary["Rock"] == 1
    assert summary["Pop"] == 1
    assert summary["skipped"] == 0
    assert set(sp.created) == {"Genre: Rock", "Genre: Pop"}
    assert ("created-Genre: Rock", ["spotify:track:t1"]) in sp.added_batches
    assert ("created-Genre: Pop", ["spotify:track:t2"]) in sp.added_batches


def test_run_counts_tracks_with_no_artist_as_skipped(tmp_path):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"]}), encoding="utf-8")
    track = {"track": {"id": "t1", "uri": "spotify:track:t1", "name": "t1", "artists": []}}
    sp = FakeSpotifyFull(saved_tracks_items=[track], artists_by_id={})

    summary = run(sp, genre_map_path=str(genre_map_path))

    assert summary["skipped"] == 1
