"""Rebuild dialogue cues from the current WAVs, never from nominal shot lengths."""
import argparse
import json
from pathlib import Path
import wave

from alien_check import dialogue, spoken_words


def duration(path):
    with wave.open(str(path)) as f:
        return f.getnframes() / f.getframerate()


def measure(script, voice, mix):
    manifest = json.loads((voice / "manifest.json").read_text())
    lines = manifest["lines"]
    spoken = dialogue(script.read_text())
    if not lines or len(lines) != len(spoken):
        raise ValueError("dialogue count differs from manifest")
    gap = float(manifest["pause_between_lines_s"])
    if not 0 <= gap < 60:
        raise ValueError("invalid pause")
    start, rows = 0, []
    for (actor, text), line in zip(spoken, lines):
        if line["text"].strip() != text.strip() or (actor.lower() == "nova") != (line["speaker"].lower() == "nova"):
            raise ValueError(f"{line['id']} dialogue differs from manifest")
        wav = voice / "lines" / Path(line["wav"]).name
        length = duration(wav)
        if not length:
            raise ValueError(f"empty line {wav}")
        end = start + length
        rows.append(dict(id=line["id"], speaker=actor, text=text.strip(), start_s=round(start, 3),
                         end_s=round(end, 3), wps=round(spoken_words(text) / length, 3)))
        start = end + gap
    total = duration(mix)
    if abs(total - end) > .05:
        raise ValueError(f"mix {total:.3f}s differs from lines + gaps {end:.3f}s")
    return dict(duration_s=round(total, 3), manifest_duration_s=manifest.get("total_duration_s"), lines=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("mix", type=Path, help="full dry WAV next to manifest.json and lines/")
    args = parser.parse_args()
    try:
        result = measure(args.script, args.mix.parent, args.mix)
    except (ValueError, OSError, KeyError, wave.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
