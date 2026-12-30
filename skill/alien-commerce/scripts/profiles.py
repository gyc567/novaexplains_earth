#!/usr/bin/env python3
"""Shared registry loader for heroines, voices, and genres."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES_DIR = ROOT / "profiles"


def _load(name: str) -> dict:
    path = PROFILES_DIR / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_heroines() -> dict:
    return _load("heroines")


def load_voices() -> dict:
    return _load("voices")


def load_genres() -> dict:
    return _load("genres")


def resolve_heroine(profile_id: str) -> dict:
    data = load_heroines()
    profiles = data["profiles"]
    if profile_id in profiles:
        return profiles[profile_id]
    for item in profiles.values():
        if profile_id in item.get("aliases", []):
            return item
    raise ValueError(f"unknown heroine profile: {profile_id}")


def known_heroine_ids() -> set:
    data = load_heroines()
    ids = set(data["profiles"].keys())
    for item in data["profiles"].values():
        ids.update(item.get("aliases", []))
    return ids


def resolve_voice(profile_id: str | None = None) -> dict:
    data = load_voices()
    pid = profile_id or data["default"]
    if pid not in data["profiles"]:
        raise ValueError(f"unknown voice profile: {pid}")
    return data["profiles"][pid]


def known_voice_ids() -> set:
    return set(load_voices()["profiles"].keys())


def resolve_genre(genre_id: str | None = None) -> dict:
    data = load_genres()
    gid = genre_id or data["default"]
    if gid not in data["genres"]:
        raise ValueError(f"unknown genre: {gid}")
    return data["genres"][gid]


def known_genre_ids() -> set:
    return set(load_genres()["genres"].keys())
