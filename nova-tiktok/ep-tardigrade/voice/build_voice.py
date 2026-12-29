#!/usr/bin/env python3
import asyncio, json, os, re, subprocess
import numpy as np
import librosa, soundfile as sf
import edge_tts

OUT_DIR = "/workspace/tardigrade/voice"
LINES_DIR = os.path.join(OUT_DIR, "lines")
os.makedirs(LINES_DIR, exist_ok=True)

NOVA_VOICE = "en-US-JennyNeural"
HEROINE_VOICE = "en-US-AriaNeural"  # locked heroine voice (2026-12-24), original, no pitch shift

LINES = [
    ("L01", "Seg1", "Heroine", "Nova, can any animal survive open space?"),
    ("L02", "Seg1", "Nova",    "Earthling, you're doing it wrong. You already have one. Dried tardigrades survived ten days exposed to space vacuum back in 2007."),
    ("L03", "Seg2", "Nova",    "Screenshot and save this survival chart. Vacuum alone barely hurt them, but unfiltered sunlight killed most of them."),
    ("L04", "Seg2", "Heroine", "So space is not harmless?"),
    ("L05", "Seg2", "Nova",    "Only three survived the harshest ultraviolet group."),
    ("L06", "Seg3", "Nova",    "As water leaves, they pull in their legs, shrink into a tun, and metabolism nearly stops."),
    ("L07", "Seg3", "Heroine", "Like pressing pause on life?"),
    ("L08", "Seg3", "Nova",    "Almost. Add water, and the pause can end."),
    ("L09", "Seg4", "Nova",    "One Antarctic species revived after thirty point five years frozen at minus twenty degrees Celsius, then reproduced."),
    ("L10", "Seg4", "Heroine", "Thirty years, then babies?"),
    ("L11", "Seg4", "Nova",    "Recovery took weeks, suggesting real damage needed repair."),
    ("L12", "Seg5", "Nova",    "One species also carries Dsup, a protein that associates with DNA and reduced X-ray damage in cultured human cells."),
    ("L13", "Seg5", "Heroine", "So they wear DNA armor?"),
    ("L14", "Seg5", "Nova",    "Partly. Shutdown first, armor second."),
    ("L15", "Seg6", "Nova",    "So save the chart: dried, paused, shielded, revived. Not invincible, just brilliantly shut down."),
    ("L16", "Seg6", "Heroine", "Team Shutdown or Team Armor?"),
    ("L17", "Seg6", "Nova",    "Comment your team. Nova knows. Now you know too."),
]

def count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+(?:-[A-Za-z0-9']+)*", text))

def measure_audio(path: str):
    y, sr = librosa.load(path, sr=24000)
    dur = len(y) / sr
    y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
    f0, vf, _ = librosa.pyin(y16, fmin=70, fmax=400, sr=16000)
    valid = f0[vf & ~np.isnan(f0)]
    f0_pyin = float(np.median(valid)) if len(valid) > 0 else 0.0
    # autocorrelation F0 (voice_match.py method)
    acf0 = []
    for i in range(0, len(y16) - 1024, 320):
        w = y16[i:i+1024]
        if np.sqrt((w**2).mean()) < 0.03: continue
        w = w - w.mean()
        ac = np.correlate(w, w, "full")[1023:]
        lo, hi = 16000 // 400, 16000 // 70
        k = lo + np.argmax(ac[lo:hi])
        if ac[k] > 0.4 * ac[0]:
            acf0.append(16000 / k)
    f0_ac = float(np.median(acf0)) if acf0 else 0.0
    return dur, f0_pyin, f0_ac

def trim_wav(in_mp3: str, out_wav: str, sr: int = 24000):
    y, s = librosa.load(in_mp3, sr=sr)
    yt, _ = librosa.effects.trim(y, top_db=32)
    # 15ms soft fade in/out to avoid clicks
    fade = min(int(0.015 * sr), len(yt) // 4)
    if fade > 0:
        yt[:fade] *= np.linspace(0, 1, fade)
        yt[-fade:] *= np.linspace(1, 0, fade)
    sf.write(out_wav, yt, sr)

def apply_atempo(in_wav: str, out_wav: str, factor: float):
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", in_wav,
        "-filter:a", f"atempo={factor:.4f}",
        "-ar", "24000", "-ac", "1", out_wav
    ], check=True)

async def synth_one(text: str, voice: str, rate_pct: int, out_mp3: str):
    rate_str = f"{rate_pct:+d}%"
    comm = edge_tts.Communicate(text, voice, rate=rate_str)
    await comm.save(out_mp3)

async def process_line(lid, seg, speaker, text, tts_text=None):
    tts_text = tts_text or text
    voice = NOVA_VOICE if speaker == "Nova" else HEROINE_VOICE
    words = count_words(text)
    target_wps = 2.82  # middle of 2.6-3.1
    raw_mp3 = os.path.join(LINES_DIR, f"{lid}_{seg}_{speaker.lower()}_raw.mp3")
    work_wav = os.path.join(LINES_DIR, f"{lid}_{seg}_{speaker.lower()}.wav")

    # Pass 1: rate 0%
    rate_pct = 0
    await synth_one(tts_text, voice, rate_pct, raw_mp3)
    trim_wav(raw_mp3, work_wav)
    dur, f0_pyin, f0_ac = measure_audio(work_wav)
    wps = words / dur

    # If outside 2.6-3.1, iterate TTS rate parameter first (up to 3 tries)
    for _ in range(3):
        if 2.62 <= wps <= 3.08:
            break
        needed_ratio = target_wps / wps
        # convert ratio to new edge-tts rate_pct
        cur_mult = 1.0 + rate_pct / 100.0
        new_mult = cur_mult * needed_ratio
        new_rate = int(round((new_mult - 1.0) * 100))
        new_rate = max(-15, min(18, new_rate))
        if new_rate == rate_pct:
            break
        rate_pct = new_rate
        await synth_one(tts_text, voice, rate_pct, raw_mp3)
        trim_wav(raw_mp3, work_wav)
        dur, f0_pyin, f0_ac = measure_audio(work_wav)
        wps = words / dur

    # If STILL outside 2.60-3.10, use atempo within [0.91, 1.10]
    atempo_used = 1.0
    if wps < 2.60 or wps > 3.10:
        desired = target_wps / wps
        desired = max(0.91, min(1.10, desired))
        tmp_wav = work_wav + ".tmp.wav"
        apply_atempo(work_wav, tmp_wav, desired)
        os.replace(tmp_wav, work_wav)
        atempo_used = desired
        dur, f0_pyin, f0_ac = measure_audio(work_wav)
        wps = words / dur

    # Pitch calibration for Nova ONLY if median F0 outside 180-198 Hz
    pitch_shift_st = 0.0
    if speaker == "Nova" and f0_pyin > 0 and not (180.0 <= f0_pyin <= 198.0):
        y_orig, sr = librosa.load(work_wav, sr=24000)
        total_st = 0.0
        for _ in range(3):
            if 182.0 <= f0_pyin <= 196.0:
                break
            delta_st = float(np.clip(12.0 * np.log2(189.0 / f0_pyin), -2.0, 2.0))
            total_st += delta_st
            y_shifted = librosa.effects.pitch_shift(y_orig, sr=sr, n_steps=total_st)
            sf.write(work_wav, y_shifted, sr)
            dur, f0_pyin, f0_ac = measure_audio(work_wav)
        pitch_shift_st = float(total_st)
        wps = words / dur

    # Save per-line mp3 too for easy listening
    line_mp3 = os.path.join(LINES_DIR, f"{lid}_{seg}_{speaker.lower()}.mp3")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", work_wav,
        "-c:a", "libmp3lame", "-b:a", "192k", line_mp3
    ], check=True)
    os.remove(raw_mp3)

    # Verify ffprobe duration
    ff_dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", work_wav
    ], text=True).strip())

    return {
        "id": lid,
        "seg": seg,
        "speaker": speaker,
        "voice": voice,
        "pitch_shift_applied": round(pitch_shift_st, 2) != 0.0,
        "text": text,
        "words": words,
        "duration_s": round(ff_dur, 3),
        "wps": round(words / ff_dur, 2),
        "f0_pyin_hz": round(f0_pyin, 1),
        "f0_ac_hz": round(f0_ac, 1),
        "tts_rate_pct": rate_pct,
        "atempo": round(atempo_used, 3),
        "pitch_shift_st": round(pitch_shift_st, 2),
        "wav": work_wav,
        "mp3": line_mp3,
    }

async def main():
    results = []
    for item in LINES:
        r = await process_line(*item)
        results.append(r)
        print(f"{r['id']} {r['seg']} {r['speaker']:7s} w={r['words']:2d} dur={r['duration_s']:5.2f}s wps={r['wps']:4.2f} F0={r['f0_pyin_hz']:5.1f}Hz (ac={r['f0_ac_hz']:5.1f}) rate={r['tts_rate_pct']:+3d}% atempo={r['atempo']:.2f} st={r['pitch_shift_st']:+.2f}")

    # Assemble dry voice track with 0.32s pause between lines (within 0.3-0.35s)
    SR = 24000
    PAUSE_S = 0.30
    pause_samples = np.zeros(int(PAUSE_S * SR), dtype=np.float32)
    chunks = []
    cursor = 0.0
    for i, r in enumerate(results):
        y, _ = librosa.load(r["wav"], sr=SR)
        r["start_s"] = round(cursor, 3)
        r["end_s"] = round(cursor + len(y) / SR, 3)
        chunks.append(y)
        cursor += len(y) / SR
        if i < len(results) - 1:
            chunks.append(pause_samples)
            cursor += PAUSE_S

    full = np.concatenate(chunks)
    # Normalize peak softly to -1 dBFS (dry voice, no BGM, no compression/echo)
    peak = np.max(np.abs(full))
    if peak > 0:
        full = full * (0.89 / peak)

    full_wav = os.path.join(OUT_DIR, "tardigrade-dry-voice-full.wav")
    full_mp3 = os.path.join(OUT_DIR, "tardigrade-dry-voice-full.mp3")
    sf.write(full_wav, full, SR)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", full_wav,
        "-c:a", "libmp3lame", "-b:a", "192k", full_mp3
    ], check=True)

    # Measure overall Nova F0 across all Nova lines concatenated
    nova_y = np.concatenate([librosa.load(r["wav"], sr=16000)[0] for r in results if r["speaker"] == "Nova"])
    f0_n, vf_n, _ = librosa.pyin(nova_y, fmin=70, fmax=400, sr=16000)
    nova_valid = f0_n[vf_n & ~np.isnan(f0_n)]
    hero_y = np.concatenate([librosa.load(r["wav"], sr=16000)[0] for r in results if r["speaker"] == "Heroine"])
    f0_h, vf_h, _ = librosa.pyin(hero_y, fmin=70, fmax=400, sr=16000)
    hero_valid = f0_h[vf_h & ~np.isnan(f0_h)]

    summary = {
        "total_duration_s": round(len(full) / SR, 3),
        "pause_between_lines_s": PAUSE_S,
        "nova_overall_median_f0_hz": round(float(np.median(nova_valid)), 1),
        "heroine_overall_median_f0_hz": round(float(np.median(hero_valid)), 1),
        "lines": results,
    }
    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\nTOTAL DURATION: {summary['total_duration_s']}s")
    print(f"NOVA OVERALL MEDIAN F0: {summary['nova_overall_median_f0_hz']} Hz")
    print(f"HEROINE (Aria) OVERALL MEDIAN F0: {summary['heroine_overall_median_f0_hz']} Hz")

asyncio.run(main())
