#!/usr/bin/env python3
"""nova-voice-studio: Parse script-draft.md, synthesize Edge TTS with auto-rate calibration, build timeline/storyboard/QC/white-model."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from profiles import resolve_voice

SEG_HDR_RE = re.compile(r"(?im)^\s*(?:#+\s*)?(?:\*\*)?Seg\s*(\d+)\b")
DIALOGUE_RE = re.compile(
    r"""(?im)^[ \t]*(?:[-*]\s*)?(?:\*\*)?(女主|地球人|Heroine|Girl|Nova)(?:\*\*)?\s*[:：][ \t]*["“]?([^\n"”]+)["”]?"""
)
ZH_RE = re.compile(r"(?im)^[ \t]*(?:中文|中文字幕|ZH)\s*[:：][ \t]*(.+)$")


def count_words(text: str) -> int:
    return len(re.findall(r"[a-zA-Z]+(?:['’][a-zA-Z]+)*|\d+", text))


def clean_spoken_text(raw: str) -> str:
    # Strip trailing metadata brackets like [L01 | 0.50-2.30s | ...]
    cleaned = re.sub(r"\s*\[L\d+[^\]]*\]\s*$", "", raw.strip())
    cleaned = cleaned.strip(' "“”')
    return cleaned


def parse_script_dialogue(text: str) -> list[dict]:
    """Extract ordered spoken lines with segment index, speaker, EN text, optional ZH subtitle, and word count."""
    lines_out: list[dict] = []
    current_seg = 1
    raw_lines = text.splitlines()
    for i, raw in enumerate(raw_lines):
        sm = SEG_HDR_RE.match(raw)
        if sm:
            current_seg = int(sm.group(1))
            continue
        dm = DIALOGUE_RE.match(raw)
        if dm:
            who_raw = dm.group(1).strip().lower()
            speaker = "nova" if who_raw == "nova" else "heroine"
            spoken = clean_spoken_text(dm.group(2))
            zh = ""
            if i + 1 < len(raw_lines):
                zm = ZH_RE.match(raw_lines[i + 1])
                if zm:
                    zh = zm.group(1).strip()
            line_id = f"L{len(lines_out) + 1:02d}"
            lines_out.append({
                "id": line_id,
                "seg": current_seg,
                "speaker": speaker,
                "text": spoken,
                "zh": zh,
                "words": count_words(spoken),
            })
    return lines_out


def choose_rate_pct(
    words: int,
    current_dur_s: float,
    target_wps: float = 2.82,
    min_wps: float = 2.60,
    max_wps: float = 3.10,
    max_dur_s: float | None = None,
) -> int:
    """Compute Edge TTS integer percentage rate adjustment to bring line inside [min_wps, max_wps] and <= max_dur_s."""
    if words <= 0 or current_dur_s <= 0:
        return 0
    cur_wps = words / current_dur_s
    desired_wps = target_wps
    if max_dur_s is not None and (words / desired_wps) > max_dur_s:
        desired_wps = min(max_wps, (words / max_dur_s) * 1.03)
    if min_wps <= cur_wps <= max_wps and (max_dur_s is None or current_dur_s <= max_dur_s):
        return 0
    ratio = desired_wps / cur_wps
    pct = round((ratio - 1.0) * 100)
    return max(-35, min(35, pct))


def build_timeline(
    measured_lines: list[dict],
    opening_sfx_sec: float = 0.0,
    gap_sec: float = 0.32,
    target_total_s: float | None = None,
) -> dict:
    """Build exact manifest timeline, QC summary, and markdown storyboard from measured line durations."""
    cursor = round(float(opening_sfx_sec), 3)
    entries = []
    qc_issues = []
    for idx, item in enumerate(measured_lines):
        dur = round(float(item["dur_s"]), 3)
        start_s = round(cursor, 3)
        end_s = round(start_s + dur, 3)
        words = int(item.get("words", count_words(item["text"])))
        wps = round(words / dur, 2) if dur > 0 else 0.0
        entry = {
            "id": item.get("id", f"L{idx + 1:02d}"),
            "seg": int(item.get("seg", 1)),
            "speaker": item["speaker"],
            "text": item["text"],
            "zh": item.get("zh", ""),
            "words": words,
            "start_s": start_s,
            "end_s": end_s,
            "dur_s": dur,
            "wps": wps,
        }
        if idx == 0 and end_s > 3.0:
            qc_issues.append(f"L01 ends at {end_s:.3f}s > 3.000s opening gate")
        if not (2.60 <= wps <= 3.10):
            qc_issues.append(f"{entry['id']} wps={wps:.2f} outside [2.60, 3.10]")
        entries.append(entry)
        cursor = end_s + gap_sec

    raw_total = round(entries[-1]["end_s"], 3) if entries else round(float(opening_sfx_sec), 3)
    total_s = round(max(raw_total, float(target_total_s)), 3) if target_total_s else raw_total

    return {
        "opening_sfx_sec": round(float(opening_sfx_sec), 3),
        "gap_sec": round(float(gap_sec), 3),
        "duration_s": total_s,
        "spoken_end_s": raw_total,
        "line_count": len(entries),
        "l01_end_s": entries[0]["end_s"] if entries else 0.0,
        "qc_pass": len(qc_issues) == 0,
        "qc_issues": qc_issues,
        "lines": entries,
    }


def render_storyboard_md(manifest: dict, voice_profile: dict) -> str:
    rows = [
        f"# Voice Storyboard ({voice_profile['id']})",
        "",
        f"- Nova voice: `{voice_profile['nova_voice']}` (native={voice_profile.get('nova_native', False)})",
        f"- Heroine voice: `{voice_profile['heroine_voice']}`",
        f"- Opening SFX offset: `{manifest['opening_sfx_sec']:.2f}s` | Gap: `{manifest['gap_sec']:.2f}s` | Total: `{manifest['duration_s']:.3f}s`",
        f"- L01 end: `{manifest['l01_end_s']:.3f}s` (gate <= 3.000s) | QC pass: `{manifest['qc_pass']}`",
        "",
        "| ID | Seg | Speaker | Start | End | Dur | Words | WPS | EN | ZH |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for ln in manifest["lines"]:
        rows.append(
            f"| {ln['id']} | Seg{ln['seg']} | {ln['speaker']} | {ln['start_s']:.3f}s | {ln['end_s']:.3f}s | {ln['dur_s']:.3f}s | {ln['words']} | {ln['wps']:.2f} | {ln['text']} | {ln['zh']} |"
        )
    return "\n".join(rows) + "\n"


def render_qc_md(manifest: dict, voice_profile: dict, target_lufs: float = -19.6) -> str:
    lines = [
        "# Voice QC Report",
        "",
        f"- Profile: `{voice_profile['id']}`",
        f"- Target loudness: `{target_lufs} LUFS`",
        f"- Total duration: `{manifest['duration_s']:.3f}s` (spoken end `{manifest['spoken_end_s']:.3f}s`)",
        f"- L01 end: `{manifest['l01_end_s']:.3f}s` ({'PASS' if manifest['l01_end_s'] <= 3.0 else 'FAIL'})",
        f"- Overall QC: `{'PASS' if manifest['qc_pass'] else 'FAIL'}`",
    ]
    if manifest["qc_issues"]:
        lines.append("")
        lines.append("## Issues")
        for issue in manifest["qc_issues"]:
            lines.append(f"- {issue}")
    return "\n".join(lines) + "\n"


def _run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr}")


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _synth_trimmed_wav(voice: str, text: str, out_wav: Path, rate_pct: int = 0) -> float:
    rate_str = f"{rate_pct:+d}%"
    with tempfile.TemporaryDirectory() as td:
        raw_mp3 = Path(td) / "raw.mp3"
        _run(["edge-tts", "--voice", voice, f"--rate={rate_str}", "--text", text, "--write-media", str(raw_mp3)])
        _run([
            "ffmpeg", "-y", "-i", str(raw_mp3),
            "-af", "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_threshold=-45dB:stop_duration=0.04",
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
        ])
    return _wav_duration(out_wav)


def run_studio(
    script_path: Path,
    out_dir: Path,
    voice_profile_id: str | None = None,
    opening_sfx_sec: float = 0.0,
    gap_sec: float = 0.32,
    target_total_s: float | None = 60.0,
    target_lufs: float = -19.6,
    white_model: bool = False,
    dry_run: bool = False,
) -> dict:
    vp = resolve_voice(voice_profile_id)
    parsed = parse_script_dialogue(script_path.read_text(encoding="utf-8"))
    if not parsed:
        raise ValueError(f"no dialogue lines found in {script_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    if dry_run:
        # Estimate durations at 2.80 wps for planning/testing without network
        measured = [dict(item, dur_s=round(max(0.8, item["words"] / 2.80), 3)) for item in parsed]
        manifest = build_timeline(measured, opening_sfx_sec=opening_sfx_sec, gap_sec=gap_sec, target_total_s=target_total_s)
        manifest["voice_profile"] = vp["id"]
        (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out_dir / "storyboard.md").write_text(render_storyboard_md(manifest, vp), encoding="utf-8")
        (out_dir / "qc-voice.md").write_text(render_qc_md(manifest, vp, target_lufs), encoding="utf-8")
        return manifest

    lines_dir = out_dir / "lines"
    lines_dir.mkdir(parents=True, exist_ok=True)
    measured = []
    for idx, item in enumerate(parsed):
        voice = vp["nova_voice"] if item["speaker"] == "nova" else vp["heroine_voice"]
        wav_path = lines_dir / f"{item['id']}.wav"
        dur = _synth_trimmed_wav(voice, item["text"], wav_path, rate_pct=0)
        max_dur = (3.0 - opening_sfx_sec - 0.05) if idx == 0 else None
        adj = choose_rate_pct(item["words"], dur, max_dur_s=max_dur)
        if adj != 0:
            dur = _synth_trimmed_wav(voice, item["text"], wav_path, rate_pct=adj)
        measured.append(dict(item, dur_s=dur, rate_pct=adj, wav=str(wav_path)))

    manifest = build_timeline(measured, opening_sfx_sec=opening_sfx_sec, gap_sec=gap_sec, target_total_s=target_total_s)
    manifest["voice_profile"] = vp["id"]

    # Concatenate into full dry mix
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        concat_entries = []
        if opening_sfx_sec > 0:
            lead = td_path / "lead.wav"
            _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{opening_sfx_sec:.3f}", "-c:a", "pcm_s16le", str(lead)])
            concat_entries.append(f"file '{lead}'")
        gap_wav = td_path / "gap.wav"
        _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{gap_sec:.3f}", "-c:a", "pcm_s16le", str(gap_wav)])
        for idx, m in enumerate(measured):
            concat_entries.append(f"file '{m['wav']}'")
            if idx + 1 < len(measured):
                concat_entries.append(f"file '{gap_wav}'")
        if target_total_s and manifest["spoken_end_s"] < target_total_s:
            pad = round(target_total_s - manifest["spoken_end_s"], 3)
            tail = td_path / "tail.wav"
            _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{pad:.3f}", "-c:a", "pcm_s16le", str(tail)])
            concat_entries.append(f"file '{tail}'")
        cl = td_path / "concat.txt"
        cl.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")
        raw_mix = td_path / "raw_mix.wav"
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(cl), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(raw_mix)])
        final_wav = out_dir / "dry-voice.wav"
        _run([
            "ffmpeg", "-y", "-i", str(raw_mix),
            "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(final_wav),
        ])

    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "storyboard.md").write_text(render_storyboard_md(manifest, vp), encoding="utf-8")
    (out_dir / "qc-voice.md").write_text(render_qc_md(manifest, vp, target_lufs), encoding="utf-8")

    if white_model:
        wm_path = out_dir / "white-model.mp4"
        _run([
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=#141923:s=720x1280:r=24:d={manifest['duration_s']:.3f}",
            "-i", str(out_dir / "dry-voice.wav"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(wm_path),
        ])
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("script", type=Path, help="path to script-draft.md")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--voice-profile", default=None)
    ap.add_argument("--opening-sfx-sec", type=float, default=0.0)
    ap.add_argument("--gap-sec", type=float, default=0.32)
    ap.add_argument("--target-total-s", type=float, default=60.0)
    ap.add_argument("--white-model", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        m = run_studio(
            args.script, args.out_dir, args.voice_profile,
            args.opening_sfx_sec, args.gap_sec, args.target_total_s,
            white_model=args.white_model, dry_run=args.dry_run,
        )
        print(json.dumps({"duration_s": m["duration_s"], "l01_end_s": m["l01_end_s"], "qc_pass": m["qc_pass"], "issues": m["qc_issues"]}, ensure_ascii=False))
        if not m["qc_pass"]:
            sys.exit(1)
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
