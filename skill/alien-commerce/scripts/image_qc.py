#!/usr/bin/env python3
"""nova-image-qc: Measure turnaround margins, standing height ratio, cover headroom, and pad turnarounds onto pure white."""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image


def _foreground_mask_white_bg(img: Image.Image, threshold: int = 242):
    rgb = img.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    min_x, min_y, max_x, max_y = w, h, -1, -1
    col_counts = [0] * w
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if r < threshold or g < threshold or b < threshold:
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y
                col_counts[x] += 1
    return (min_x, min_y, max_x, max_y), col_counts


def _estimate_two_figure_ratio(img: Image.Image, col_counts: list[int], threshold: int = 242) -> dict | None:
    """On a 2-figure white-bg height-scale ref, find left/right figure vertical spans and Nova/Heroine ratio."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    # Find largest empty vertical gap near middle (30%..70% of width)
    mid_lo, mid_hi = int(w * 0.30), int(w * 0.70)
    zero_runs = []
    run_start = None
    for x in range(mid_lo, mid_hi):
        if col_counts[x] == 0:
            if run_start is None:
                run_start = x
        else:
            if run_start is not None:
                zero_runs.append((run_start, x - 1))
                run_start = None
    if run_start is not None:
        zero_runs.append((run_start, mid_hi - 1))
    if not zero_runs:
        return None
    best_gap = max(zero_runs, key=lambda r: r[1] - r[0])
    split_x = (best_gap[0] + best_gap[1]) // 2

    def span_in(x0: int, x1: int):
        top, bot = h, -1
        for y in range(h):
            for x in range(x0, x1):
                r, g, b = px[x, y]
                if r < threshold or g < threshold or b < threshold:
                    if y < top:
                        top = y
                    if y > bot:
                        bot = y
        return (top, bot) if bot >= top else None

    left = span_in(0, split_x)
    right = span_in(split_x + 1, w)
    if not left or not right:
        return None
    h_left = left[1] - left[0] + 1
    h_right = right[1] - right[0] + 1
    taller, shorter = max(h_left, h_right), min(h_left, h_right)
    ratio = round(taller / float(shorter), 4) if shorter > 0 else 0.0
    foot_diff = abs(left[1] - right[1])
    return {
        "left_height_px": h_left,
        "right_height_px": h_right,
        "ratio": ratio,
        "foot_alignment_diff_px": foot_diff,
        "within_110_114": 1.10 <= ratio <= 1.14,
    }


def _estimate_cover_headroom(img: Image.Image) -> float:
    """Estimate clean top-band headroom ratio for 9:16 cover candidates by scanning row vertical-gradient energy."""
    gray = img.convert("L").resize((180, 320))
    w, h = gray.size
    px = gray.load()
    # Compare each row to the top 4% band mean & row-to-row contrast
    top_vals = [px[x, y] for y in range(max(1, int(h * 0.04))) for x in range(w)]
    top_mean = sum(top_vals) / len(top_vals)
    clean_rows = 0
    for y in range(int(h * 0.45)):
        row_diff = sum(abs(px[x, y] - top_mean) for x in range(w)) / w
        row_edge = sum(abs(px[x, y] - px[max(0, x - 1), y]) for x in range(1, w)) / (w - 1)
        if row_diff < 42 and row_edge < 14:
            clean_rows += 1
        else:
            break
    return round(clean_rows / float(h), 4)


def check_image(path: Path, mode: str = "turnaround") -> dict:
    img = Image.open(path)
    w, h = img.size
    aspect = round(w / float(h), 4)
    warnings = []
    report = {
        "path": str(path),
        "mode": mode,
        "width": w,
        "height": h,
        "aspect_ratio": aspect,
        "warnings": warnings,
    }

    if mode in ("turnaround", "height-ref"):
        (x0, y0, x1, y1), col_counts = _foreground_mask_white_bg(img)
        if x1 < x0:
            warnings.append("no foreground content detected on white background")
            return report
        top_pct = round(y0 / float(h), 4)
        bot_pct = round((h - 1 - y1) / float(h), 4)
        left_pct = round(x0 / float(w), 4)
        right_pct = round((w - 1 - x1) / float(w), 4)
        report["margins"] = {
            "top_px": y0, "top_pct": top_pct,
            "bottom_px": h - 1 - y1, "bottom_pct": bot_pct,
            "left_px": x0, "left_pct": left_pct,
            "right_px": w - 1 - x1, "right_pct": right_pct,
        }
        if top_pct < 0.05:
            warnings.append(f"top margin {top_pct*100:.1f}% ({y0}px) < 5% edge clearance")
        if bot_pct < 0.05:
            warnings.append(f"bottom margin {bot_pct*100:.1f}% ({h - 1 - y1}px) < 5% edge clearance")
        if mode == "height-ref":
            ratio_info = _estimate_two_figure_ratio(img, col_counts)
            report["height_ratio"] = ratio_info
            if ratio_info and not ratio_info["within_110_114"]:
                warnings.append(f"height ratio {ratio_info['ratio']}x outside 1.10-1.14x")
    elif mode in ("firstframe", "cover"):
        if w != 720 or h != 1280:
            warnings.append(f"resolution {w}x{h} != 720x1280")
        headroom = _estimate_cover_headroom(img)
        report["estimated_headroom_pct"] = headroom
        if mode == "cover" and headroom < 0.22:
            warnings.append(f"cover candidate headroom {headroom*100:.1f}% < 22% (risk of title hitting heads)")

    report["pass"] = len(warnings) == 0
    return report


def pad_turnaround(in_path: Path, out_path: Path, scale: float = 0.88) -> dict:
    """Pad a tight white-background turnaround onto a pure #FFFFFF canvas without regenerating pixels."""
    if not (0.50 <= scale <= 0.98):
        raise ValueError("scale must be between 0.50 and 0.98")
    img = Image.open(in_path).convert("RGB")
    w, h = img.size
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    ox = (w - new_w) // 2
    oy = (h - new_h) // 2
    canvas.paste(resized, (ox, oy))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=95)
    return {"input": str(in_path), "output": str(out_path), "size": [w, h], "scale": scale, "offset": [ox, oy]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check")
    p_chk.add_argument("image", type=Path)
    p_chk.add_argument("--mode", default="turnaround", choices=["turnaround", "height-ref", "firstframe", "cover"])

    p_pad = sub.add_parser("pad-turnaround")
    p_pad.add_argument("image", type=Path)
    p_pad.add_argument("--out", type=Path, required=True)
    p_pad.add_argument("--scale", type=float, default=0.88)

    args = ap.parse_args()
    try:
        if args.cmd == "check":
            res = check_image(args.image, args.mode)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if not res["pass"]:
                sys.exit(2)
        elif args.cmd == "pad-turnaround":
            res = pad_turnaround(args.image, args.out, args.scale)
            print(json.dumps(res, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
