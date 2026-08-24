import os

import pytest

from spotify_genre_sorter.playlist_names import load_playlist_names, resolve_playlist_name

NAMES_PATH = os.path.join(os.path.dirname(__file__), "..", "playlist_names.yaml")


@pytest.fixture
def names():
    return load_playlist_names(NAMES_PATH)


def test_load_playlist_names_returns_dict_of_strings(names):
    assert names["Rock"] == "Komşu Rahatsız Eden"
    assert isinstance(names["Pop"], str)


def test_resolve_playlist_name_returns_mapped_name(names):
    assert resolve_playlist_name("Jazz", names) == "Kafa Toplamalık"


def test_resolve_playlist_name_falls_back_to_category_when_missing():
    assert resolve_playlist_name("Unknown", {"Rock": "X"}) == "Unknown"
