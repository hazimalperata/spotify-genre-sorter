import yaml


def load_playlist_names(path: str) -> dict[str, str]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_playlist_name(category: str, names: dict[str, str]) -> str:
    return names.get(category, category)
