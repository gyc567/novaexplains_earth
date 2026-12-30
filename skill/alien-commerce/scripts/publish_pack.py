#!/usr/bin/env python3
"""nova-publish-pack: Extract validated platform copy, check <=14MB MP4s, stage 8-file publish package + checksums + sync commands."""
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
FILENAME_TAIL_RE = re.compile(r"\b[\w.-]+\.(?:mp4|mov|jpg|jpeg|png|webp|txt)\b", re.I)

SECTION_PATTERNS = {
    "caption-tiktok.txt": [
        r"\*\*TikTok\s*文案[：:]\*\*\s*\n+([^\n]+)",
        r"TikTok\s*文案[：:]\s*\n+([^\n]+)",
    ],
    "comment-tiktok.txt": [
        r"\*\*TikTok\s*(?:置顶评论|站队评论)(?:草稿)?[：:]\*\*\s*\n+([^\n]+)",
        r"TikTok\s*(?:置顶评论|站队评论)(?:草稿)?[：:]\s*\n+([^\n]+)",
    ],
    "caption-douyin.txt": [
        r"\*\*抖音(?:中文)?文案(?:草稿)?[：:]\*\*\s*\n+([^\n]+)",
        r"抖音(?:中文)?文案(?:草稿)?[：:]\s*\n+([^\n]+)",
    ],
    "comment-douyin.txt": [
        r"\*\*抖音(?:站队|置顶)?评论(?:草稿)?[：:]\*\*\s*\n+([^\n]+)",
        r"抖音(?:站队|置顶)?评论(?:草稿)?[：:]\s*\n+([^\n]+)",
    ],
}


def extract_copy(script_text: str) -> dict[str, str]:
    extracted = {}
    missing = []
    for fname, patterns in SECTION_PATTERNS.items():
        val = None
        for pat in patterns:
            m = re.search(pat, script_text)
            if m:
                val = m.group(1).strip().strip("`")
                break
        if not val:
            missing.append(fname)
        else:
            extracted[fname] = val
    if missing:
        raise ValueError("missing publish copy sections in script: " + ", ".join(missing))
    validate_copy(extracted)
    return extracted


def validate_copy(copy_map: dict[str, str]) -> None:
    errors = []
    for fname, txt in copy_map.items():
        if FILENAME_TAIL_RE.search(txt):
            errors.append(f"{fname} contains filename tail: {FILENAME_TAIL_RE.findall(txt)}")
        if fname.endswith("-tiktok.txt") and CJK_RE.search(txt):
            errors.append(f"{fname} contains Chinese characters (TikTok copy must be English-only)")
    if errors:
        raise ValueError("; ".join(errors))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_package(
    script_path: Path,
    out_dir: Path,
    tiktok_mp4: Path | None = None,
    douyin_mp4: Path | None = None,
    cover_en: Path | None = None,
    cover_zh: Path | None = None,
    episode_slug: str = "episode",
    copy_only: bool = False,
) -> dict:
    copy_map = extract_copy(script_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    staged = {}
    for fname, content in copy_map.items():
        p = out_dir / fname
        p.write_text(content + "\n", encoding="utf-8")
        staged[fname] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}

    if not copy_only:
        media_map = {
            "upload-tiktok-en.mp4": tiktok_mp4,
            "upload-douyin.mp4": douyin_mp4,
            "cover-en.jpg": cover_en,
            "cover-zh.jpg": cover_zh,
        }
        for dst_name, src in media_map.items():
            if not src or not src.is_file():
                raise FileNotFoundError(f"missing required media for {dst_name}: {src}")
            if dst_name.endswith(".mp4") and src.stat().st_size > 14 * 1024 * 1024:
                raise ValueError(f"{dst_name} exceeds 14 MiB limit ({src.stat().st_size / (1024*1024):.2f} MiB)")
            dst = out_dir / dst_name
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            staged[dst_name] = {"bytes": dst.stat().st_size, "sha256": sha256_file(dst)}

    manifest = {
        "episode": episode_slug,
        "file_count": len(staged),
        "files": staged,
        "recommended_commands": {
            "mac_serial_sync_note": f"Transfer small files (.jpg/.txt) first, then transfer upload-tiktok-en.mp4 and upload-douyin.mp4 ONE BY ONE to ~/Downloads/nova-publish-{episode_slug}/",
            "safe_git_push": "find . -name '.DS_Store' -delete && git status --short && git -c http.version=HTTP/1.1 -c http.postBuffer=524288000 push origin main",
        },
    }
    (out_dir / "manifest.sha256.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--episode", default="episode")
    ap.add_argument("--tiktok-mp4", type=Path, default=None)
    ap.add_argument("--douyin-mp4", type=Path, default=None)
    ap.add_argument("--cover-en", type=Path, default=None)
    ap.add_argument("--cover-zh", type=Path, default=None)
    ap.add_argument("--copy-only", action="store_true", help="only extract & validate the 4 txt files")
    args = ap.parse_args()
    try:
        res = stage_package(
            args.script, args.out_dir,
            args.tiktok_mp4, args.douyin_mp4, args.cover_en, args.cover_zh,
            args.episode, args.copy_only,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
