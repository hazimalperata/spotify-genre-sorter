from spotify_genre_sorter import cli


def test_main_prints_summary(monkeypatch, capsys):
    monkeypatch.setattr(cli, "get_spotify_client", lambda: object())
    monkeypatch.setattr(cli, "run", lambda sp, genre_map_path: {"Rock": 3, "Pop": 1, "skipped": 2})
    monkeypatch.setattr("sys.argv", ["prog"])

    cli.main()

    out = capsys.readouterr().out
    assert "Rock: 3 new track(s) added" in out
    assert "Pop: 1 new track(s) added" in out
    assert "Skipped (no artist data): 2" in out
