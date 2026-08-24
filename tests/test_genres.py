import os
import pytest

from spotify_genre_sorter.genres import load_genre_map, match_category

GENRE_MAP_PATH = os.path.join(os.path.dirname(__file__), "..", "genre_map.yaml")


@pytest.fixture
def genre_map():
    return load_genre_map(GENRE_MAP_PATH)


def test_load_genre_map_returns_dict_of_lists(genre_map):
    assert "Rock" in genre_map
    assert isinstance(genre_map["Rock"], list)


def test_radiohead_alternative_rock_matches_rock(genre_map):
    assert match_category(["alternative rock", "art rock", "permanent wave"], genre_map) == "Rock"


def test_linkin_park_nu_metal_matches_rock(genre_map):
    assert match_category(["nu metal", "rap metal", "post-grunge"], genre_map) == "Rock"


def test_twenty_one_pilots_modern_rock_matches_rock(genre_map):
    assert match_category(["modern rock", "alternative pop rock"], genre_map) == "Rock"


def test_dance_pop_matches_pop_not_rock(genre_map):
    assert match_category(["dance pop"], genre_map) == "Pop"


def test_empty_genres_falls_to_other(genre_map):
    assert match_category([], genre_map) == "Other"


def test_unmatched_genre_falls_to_other(genre_map):
    assert match_category(["some obscure unclassified tag"], genre_map) == "Other"
