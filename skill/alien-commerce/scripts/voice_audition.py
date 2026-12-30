#!/usr/bin/env python3
"""Generate normalized -16 LUFS audition samples from profiles/voices.json + Seg1 pairing demo."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from profiles import load_voices, resolve_voice


def run_cmd(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")


def synthesize_normalized(voice: str, text: str, out_mp3: Path, rate: str = "+0%", target_lufs: float = -16.0) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        raw_mp3 = Path(td) / "raw.mp3"
        run_cmd(["edge-tts", "--voice", voice, f"--rate={rate}", "--text", text, "--write-media", str(raw_mp3)])
        run_cmd([
            "ffmpeg", "-y", "-i", str(raw_mp3),
            "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
            "-ar", "48000", "-ac", "1", "-b:a", "192k", str(out_mp3),
        ])


def build_audition_plan(out_dir: Path, pair_profile: str | None = None) -> dict:
    voices_cfg = load_voices()
    pool = voices_cfg.get("audition_pool", {})
    pair = resolve_voice(pair_profile)
    samples = []
    for role in ("nova", "heroine"):
        for item in pool.get(role, []):
            samples.append({
                "role": role,
                "id": item["id"],
                "label": item["label"],
                "voice": item["voice"],
                "text": item["sample_text"],
                "output": str(out_dir / f"{item['id']}.mp3"),
            })
    seg1_demo = {
        "pair_profile": pair["id"],
        "nova_voice": pair["nova_voice"],
        "heroine_voice": pair["heroine_voice"],
        "lines": [
            {"speaker": "heroine", "voice": pair["heroine_voice"], "text": "Dish soap ruins cast iron?"},
            {"speaker": "nova", "voice": pair["nova_voice"], "text": "No, one quick wash with soap won't strip seasoned iron."},
            {"speaker": "nova", "voice": pair["nova_voice"], "text": "Heated oil forms a hard protective layer."},
        ],
        "output": str(out_dir / f"seg1-demo-{pair['id']}.mp3"),
    }
    return {"out_dir": str(out_dir), "samples": samples, "seg1_demo": seg1_demo}


def execute_audition(out_dir: Path, pair_profile: str | None = None, dry_run: bool = False) -> dict:
    plan = build_audition_plan(out_dir, pair_profile)
    if dry_run:
        return plan
    out_dir.mkdir(parents=True, exist_ok=True)
    for s in plan["samples"]:
        synthesize_normalized(s["voice"], s["text"], Path(s["output"]))
    demo = plan["seg1_demo"]
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        wavs = []
        for idx, line in enumerate(demo["lines"], 1):
            raw = td_path / f"d{idx}.mp3"
            wav = td_path / f"d{idx}.wav"
            run_cmd(["edge-tts", "--voice", line["voice"], "--text", line["text"], "--write-media", str(raw)])
            run_cmd(["ffmpeg", "-y", "-i", str(raw), "-af", "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_threshold=-45dB:stop_duration=0.05", "-ar", "48000", "-ac", "1", str(wav)])
            wavs.append(wav)
        gap = td_path / "gap.wav"
        run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.32", str(gap)])
        concat_list = td_path / "concat.txt"
        entries = []
        for i, w in enumerate(wavs):
            entries.append(f"file '{w}'")
            if i + 1 < len(wavs):
                entries.append(f"file '{gap}'")
        concat_list.write_text("\n".join(entries) + "\n", encoding="utf-8")
        run_cmd([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11",
            "-ar", "48000", "-ac", "1", "-b:a", "192k", demo["output"],
        ])
    (out_dir / "audition-manifest.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return plan


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--pair", default=None, help="voice profile id for 10s Seg1 pairing demo")
    ap.add_argument("--dry-run", action="store_true", help="print plan JSON without calling edge-tts")
    args = ap.parse_args()
    try:
        res = execute_audition(args.out_dir, args.pair, args.dry_run)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
