#!/usr/bin/env python3
"""nova-episode-init: Scaffold a v4 Nova episode directory and pre-populated project.json."""
import argparse
import copy
import json
import sys
from pathlib import Path

from profiles import resolve_genre, resolve_heroine, resolve_voice

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/project.json"
SUBDIRS = ("firstframes", "assets", "voice", "segments", "assembly", "covers", "publish")


def init_episode(
    out_dir: Path,
    episode: str,
    title: str,
    heroine: str = "western-mature",
    voice_profile: str = "nova-hollie-emma",
    genre: str = "science",
    force: bool = False,
) -> Path:
    h = resolve_heroine(heroine)
    v = resolve_voice(voice_profile)
    g = resolve_genre(genre)

    ep_dir = out_dir / episode
    proj_path = ep_dir / "project.json"
    if proj_path.exists() and not force:
        raise FileExistsError(f"project.json already exists at {proj_path} (pass --force to overwrite)")

    ep_dir.mkdir(parents=True, exist_ok=True)
    for sub in SUBDIRS:
        (ep_dir / sub).mkdir(exist_ok=True)

    proj = copy.deepcopy(json.loads(TEMPLATE.read_text(encoding="utf-8")))
    proj["episode"] = episode
    proj["title"] = title
    proj["state"] = "topic"
    proj["workflow_version"] = 4
    proj["heroine_profile"] = h["id"]
    proj["voice_profile"] = v["id"]
    proj["genre"] = g["id"]
    proj["locks"]["heroine_voice"] = v["heroine_voice"]
    if v.get("nova_native"):
        proj["locks"]["nova_voice"] = v["nova_voice"]
    proj["confirmations"] = {"script": False, "firstframe": False, "publish": False}
    proj["topic_screening"] = {
        "genre": g["id"],
        "min_three_filter_score": g["min_three_filter_score"],
        "candidates": [],
        "selected": "",
        "three_filter_scores": {"hook_curiosity": None, "micro_visualizability": None, "share_debate": None},
    }
    proj["artifacts"].update({
        "mix": "voice/dry-voice.wav",
        "timeline": "voice/manifest.json",
        "storyboard": "voice/storyboard.md",
        "rough_cut": "voice/white-model.mp4",
        "frames": "firstframes/firstframe-plan.md",
        "shot_qc": "segments/shot-qc.md",
        "master": "assembly/master-tiktok-en.mp4",
        "tiktok_upload": "publish/package/upload-tiktok-en.mp4",
        "tiktok_cover": "publish/package/cover-en.jpg",
        "tiktok_copy": "publish/package/caption-tiktok.txt",
        "douyin_upload": "publish/package/upload-douyin.mp4",
        "douyin_cover": "publish/package/cover-zh.jpg",
        "douyin_copy": "publish/package/caption-douyin.txt",
    })

    proj_path.write_text(json.dumps(proj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ep_dir


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, required=True, help="parent directory for episodes")
    ap.add_argument("--episode", required=True, help="episode slug, e.g. ep-new-topic")
    ap.add_argument("--title", required=True, help="episode working title")
    ap.add_argument("--heroine", default="western-mature")
    ap.add_argument("--voice-profile", default="nova-hollie-emma")
    ap.add_argument("--genre", default="science", choices=["science", "satire"])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    try:
        ep_dir = init_episode(args.out_dir, args.episode, args.title, args.heroine, args.voice_profile, args.genre, args.force)
        print(json.dumps({"episode_dir": str(ep_dir), "project_json": str(ep_dir / "project.json")}, ensure_ascii=False))
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
