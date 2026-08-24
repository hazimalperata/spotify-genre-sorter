import yaml

from spotify_genre_sorter import sync


class FakeSpotifyFull:
    def __init__(self, saved_tracks_items, playlists=None, items_by_playlist=None):
        self.saved_tracks_items = saved_tracks_items
        self.playlists = playlists or []
        self.items_by_playlist = items_by_playlist or {}
        self.created = []
        self.added_batches = []

    def current_user_saved_tracks(self, limit, offset):
        if offset == 0:
            return {"items": self.saved_tracks_items, "next": None}
        return {"items": [], "next": None}

    def me(self):
        return {"id": "user1"}

    def current_user_playlists(self, limit, offset):
        if offset == 0:
            return {"items": self.playlists, "next": None}
        return {"items": [], "next": None}

    def current_user_playlist_create(self, name, public):
        new_id = f"created-{name}"
        self.created.append(name)
        return {"id": new_id}

    def playlist_items(self, playlist_id, limit, offset, fields):
        if offset == 0:
            return self.items_by_playlist.get(playlist_id, {"items": [], "next": None})
        return {"items": [], "next": None}

    def playlist_add_items(self, playlist_id, uris):
        self.added_batches.append((playlist_id, list(uris)))


def make_saved_track(track_id, artist_name):
    return {
        "track": {
            "id": track_id,
            "uri": f"spotify:track:{track_id}",
            "name": track_id,
            "artists": [{"name": artist_name}],
        }
    }


def test_run_groups_by_category_and_adds_new_tracks(tmp_path, monkeypatch):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"], "Pop": ["pop"]}), encoding="utf-8")

    playlist_names_path = tmp_path / "playlist_names.yaml"
    playlist_names_path.write_text(yaml.dump({"Rock": "Test Rock Name", "Pop": "Test Pop Name"}), encoding="utf-8")

    genres_by_artist = {
        "Radiohead": ["alternative rock"],
        "Some Pop Artist": ["dance pop"],
    }
    monkeypatch.setattr(sync, "fetch_artist_genres", lambda names, api_key: genres_by_artist)

    sp = FakeSpotifyFull(
        saved_tracks_items=[make_saved_track("t1", "Radiohead"), make_saved_track("t2", "Some Pop Artist")],
    )

    summary = sync.run(sp, "fake-lastfm-key", genre_map_path=str(genre_map_path), playlist_names_path=str(playlist_names_path))

    assert summary["Rock"] == 1
    assert summary["Pop"] == 1
    assert summary["skipped"] == 0
    assert set(sp.created) == {"Test Rock Name", "Test Pop Name"}
    assert ("created-Test Rock Name", ["spotify:track:t1"]) in sp.added_batches
    assert ("created-Test Pop Name", ["spotify:track:t2"]) in sp.added_batches


def test_run_counts_tracks_with_no_artist_as_skipped(tmp_path, monkeypatch):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"]}), encoding="utf-8")

    playlist_names_path = tmp_path / "playlist_names.yaml"
    playlist_names_path.write_text(yaml.dump({"Rock": "Test Rock Name"}), encoding="utf-8")

    monkeypatch.setattr(sync, "fetch_artist_genres", lambda names, api_key: {})
    track = {"track": {"id": "t1", "uri": "spotify:track:t1", "name": "t1", "artists": []}}
    sp = FakeSpotifyFull(saved_tracks_items=[track])

    summary = sync.run(sp, "fake-lastfm-key", genre_map_path=str(genre_map_path), playlist_names_path=str(playlist_names_path))

    assert summary["skipped"] == 1


def test_run_is_idempotent_and_skips_tracks_already_in_existing_playlist(tmp_path, monkeypatch):
    genre_map_path = tmp_path / "genre_map.yaml"
    genre_map_path.write_text(yaml.dump({"Rock": ["rock"]}), encoding="utf-8")

    playlist_names_path = tmp_path / "playlist_names.yaml"
    playlist_names_path.write_text(yaml.dump({"Rock": "Test Rock Name"}), encoding="utf-8")

    genres_by_artist = {"Radiohead": ["alternative rock"]}
    monkeypatch.setattr(sync, "fetch_artist_genres", lambda names, api_key: genres_by_artist)

    existing_playlist = {"id": "p-existing", "name": "Test Rock Name", "owner": {"id": "user1"}}
    sp = FakeSpotifyFull(
        saved_tracks_items=[make_saved_track("t1", "Radiohead")],
        playlists=[existing_playlist],
        items_by_playlist={
            "p-existing": {
                "items": [{"track": {"uri": "spotify:track:t1"}}],
                "next": None,
            }
        },
    )

    summary = sync.run(sp, "fake-lastfm-key", genre_map_path=str(genre_map_path), playlist_names_path=str(playlist_names_path))

    assert summary["Rock"] == 0
    assert sp.created == []
    assert sp.added_batches == []
