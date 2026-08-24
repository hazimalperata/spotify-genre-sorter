import pytest

from spotify_genre_sorter.auth import require_env


def test_require_env_returns_value_when_set(monkeypatch):
    monkeypatch.setenv("TEST_VAR_XYZ", "hello")
    assert require_env("TEST_VAR_XYZ") == "hello"


def test_require_env_raises_when_missing(monkeypatch):
    monkeypatch.delenv("TEST_VAR_XYZ", raising=False)
    with pytest.raises(RuntimeError, match="TEST_VAR_XYZ"):
        require_env("TEST_VAR_XYZ")
