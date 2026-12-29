"""Build a self-contained local storyboard player. No network or new generation."""
import argparse
import base64
import csv
import json
from pathlib import Path
import wave

from timeline import duration

MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build(timeline, mix, board):
    data = json.loads(timeline.read_text())
    if abs(duration(mix) - data["duration_s"]) > .05:
        raise ValueError("dry mix and timeline differ")
    assets, shots = {}, []
    with board.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            t = float(row["start_s"])
            if not 0 <= t < data["duration_s"] or (shots and t <= shots[-1]["start_s"]):
                raise ValueError(f"shot out of order or range at {t}")
            for key in ("frame", "overlay"):
                name = row[key].strip()
                row[key] = name
                if not name and key == "overlay":
                    continue
                path = (board.parent / name).resolve()
                if not path.is_relative_to(board.parent.resolve()) or path.suffix.lower() not in MIME:
                    raise ValueError(f"invalid local image: {name}")
                if name not in assets:
                    assets[name] = uri(path, MIME[path.suffix.lower()])
            shots.append(dict(start_s=t, frame=row["frame"], overlay=row["overlay"]))
    if not shots or shots[0]["start_s"] != 0:
        raise ValueError("first frame must start at 0")
    payload = json.dumps(dict(lines=data["lines"], shots=shots, assets=assets), ensure_ascii=False)
    template = Path(__file__).resolve().parents[1] / "templates/rough-cut.html"
    return template.read_text().replace("__MIX__", uri(mix, "audio/wav")).replace("__BOARD__", payload.replace("<", "\\u003c"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("timeline", "mix", "board", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        page = build(args.timeline, args.mix, args.board)
        with args.output.open("x", encoding="utf-8") as out:
            out.write(page)
    except (ValueError, OSError, KeyError, wave.Error) as exc:
        parser.error(str(exc))
