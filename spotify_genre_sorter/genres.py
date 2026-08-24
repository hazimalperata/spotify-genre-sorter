import yaml


def load_genre_map(path: str) -> dict[str, list[str]]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def match_category(artist_genres: list[str], genre_map: dict[str, list[str]]) -> str:
    lowered_genres = [g.lower() for g in artist_genres]
    for category, keywords in genre_map.items():
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if any(keyword_lower in genre for genre in lowered_genres):
                return category
    return "Other"
