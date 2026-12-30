#!/usr/bin/env python3
"""nova-post-production: Cheat-sheet renderer, dual-platform 2-pass -16 LUFS assembler, and whale-style cover factory."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CJK_RE = re.compile(r"[\u4e00-\u9fff]")

EN_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/sand-box/google/Fira Sans/FiraSans-Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
]

ZH_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int, cjk: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = ZH_FONT_CANDIDATES if cjk else EN_FONT_CANDIDATES
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def assert_no_cjk(text: str, label: str) -> None:
    if CJK_RE.search(text or ""):
        raise ValueError(f"{label} must be English-only (found Chinese characters): {text}")


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    if not text:
        return []
    if CJK_RE.search(text):
        lines, cur = [], ""
        for ch in text:
            if draw.textlength(cur + ch, font=font) <= max_w or not cur:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
        return lines
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if draw.textlength(cand, font=font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_cheat_sheet(spec: dict, out_path: Path, bilingual: bool = False, width: int = 720, height: int = 1280) -> dict:
    """Render high-contrast dark-slate translucent cheat sheet PNG (<=55% preferred, <=65% hard cap)."""
    title_en = spec["title_en"]
    subtitle_en = spec.get("subtitle_en", "")
    footer_en = spec.get("footer_en", "")
    rows = spec.get("rows", [])
    if not bilingual:
        assert_no_cjk(title_en, "cheat-sheet title_en")
        assert_no_cjk(subtitle_en, "cheat-sheet subtitle_en")
        assert_no_cjk(footer_en, "cheat-sheet footer_en")
        for r in rows:
            assert_no_cjk(r.get("label_en", ""), "row label_en")
            assert_no_cjk(r.get("detail_en", ""), "row detail_en")

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad_x = 34
    card_x0, card_x1 = pad_x, width - pad_x
    inner_w = (card_x1 - card_x0) - 48

    f_title = load_font(30, cjk=False)
    f_title_zh = load_font(22, cjk=True)
    f_sub = load_font(18, cjk=bilingual)
    f_label = load_font(22, cjk=False)
    f_detail = load_font(18, cjk=False)
    f_zh = load_font(18, cjk=True)
    f_foot = load_font(15, cjk=bilingual)

    # Pre-measure height so card stays compact & crisp
    y_cursor = 26
    y_cursor += 38
    if bilingual and spec.get("title_zh"):
        y_cursor += 28
    if subtitle_en:
        y_cursor += 24
    y_cursor += 16  # divider

    row_layouts = []
    for r in rows:
        lbl_lines = wrap_text(draw, r.get("label_en", ""), f_label, inner_w - 22)
        det_lines = wrap_text(draw, r.get("detail_en", ""), f_detail, inner_w - 22)
        zh_lines = []
        if bilingual:
            zh_txt = " ".join(x for x in (r.get("label_zh", ""), r.get("detail_zh", "")) if x)
            zh_lines = wrap_text(draw, zh_txt, f_zh, inner_w - 22)
        block_h = 12 + len(lbl_lines) * 26 + len(det_lines) * 22 + len(zh_lines) * 24 + 12
        row_layouts.append((r, lbl_lines, det_lines, zh_lines, block_h))
        y_cursor += block_h + 10

    foot_lines = []
    if footer_en or (bilingual and spec.get("footer_zh")):
        foot_txt = footer_en if not bilingual else " / ".join(x for x in (footer_en, spec.get("footer_zh", "")) if x)
        foot_lines = wrap_text(draw, foot_txt, f_foot, inner_w)
        y_cursor += len(foot_lines) * 20 + 16
    y_cursor += 16

    card_h = y_cursor
    height_ratio = round(card_h / float(height), 4)
    if height_ratio > 0.65:
        raise ValueError(f"cheat-sheet card height {height_ratio*100:.1f}% exceeds 65% max gate")

    # Position card in upper-middle band with head-clearance
    card_y0 = int(spec.get("card_y_ratio", 0.085) * height)
    card_y1 = card_y0 + card_h

    # High-contrast dark slate translucent card + cyan accent border
    draw.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=24, fill=(12, 18, 30, 226), outline=(88, 196, 255, 220), width=3)

    cy = card_y0 + 24
    draw.text((card_x0 + 24, cy), title_en, font=f_title, fill=(255, 255, 255, 255))
    cy += 38
    if bilingual and spec.get("title_zh"):
        draw.text((card_x0 + 24, cy), spec["title_zh"], font=f_title_zh, fill=(155, 220, 255, 255))
        cy += 28
    if subtitle_en:
        sub_txt = subtitle_en if not bilingual else " · ".join(x for x in (subtitle_en, spec.get("subtitle_zh", "")) if x)
        draw.text((card_x0 + 24, cy), sub_txt, font=f_sub, fill=(190, 205, 225, 255))
        cy += 24
    draw.line([(card_x0 + 24, cy + 4), (card_x1 - 24, cy + 4)], fill=(88, 196, 255, 130), width=2)
    cy += 16

    accents = {
        "ok": (66, 214, 146, 255),
        "warn": (255, 186, 73, 255),
        "danger": (255, 102, 102, 255),
        "info": (96, 196, 255, 255),
    }
    for r, lbl_lines, det_lines, zh_lines, block_h in row_layouts:
        col = accents.get(r.get("accent", "info"), accents["info"])
        draw.rounded_rectangle([card_x0 + 20, cy, card_x1 - 20, cy + block_h], radius=14, fill=(24, 34, 52, 215))
        draw.rounded_rectangle([card_x0 + 20, cy, card_x0 + 28, cy + block_h], radius=4, fill=col)
        ry = cy + 10
        for ln in lbl_lines:
            draw.text((card_x0 + 40, ry), ln, font=f_label, fill=col)
            ry += 26
        for ln in det_lines:
            draw.text((card_x0 + 40, ry), ln, font=f_detail, fill=(235, 242, 252, 255))
            ry += 22
        for ln in zh_lines:
            draw.text((card_x0 + 40, ry), ln, font=f_zh, fill=(185, 210, 238, 255))
            ry += 24
        cy += block_h + 10

    if foot_lines:
        cy += 4
        for ln in foot_lines:
            draw.text((card_x0 + 24, cy), ln, font=f_foot, fill=(175, 190, 210, 240))
            cy += 20

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return {
        "path": str(out_path),
        "bilingual": bilingual,
        "card_height_px": card_h,
        "height_ratio": height_ratio,
        "within_55pct": height_ratio <= 0.55,
        "within_65pct": height_ratio <= 0.65,
    }


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs == 100:
        s += 1
        cs = 0
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass_subtitles(
    manifest: dict,
    opening_title_en: str = "",
    opening_title_zh: str = "",
    opening_duration_s: float = 3.5,
    disclaimer: str = "",
    team_card: str = "",
    team_start_s: float = 54.5,
    platform: str = "tiktok",
) -> str:
    r"""Build bug-free ASS subtitle script (EN 46pt top, ZH 32pt bottom, explicit \N, zero burned-in AI label)."""
    if platform == "tiktok":
        assert_no_cjk(opening_title_en, "TikTok opening title")
        assert_no_cjk(team_card, "TikTok team card")

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,DejaVu Sans,46,&H00FFFFFF,&H000000FF,&H00141414,&H64000000,-1,0,0,0,100,100,0,0,1,3.2,1.5,2,36,36,158,1
Style: ZH,Noto Sans CJK SC,32,&H00D8F0FF,&H000000FF,&H00141414,&H64000000,-1,0,0,0,100,100,0,0,1,2.6,1.2,2,36,36,108,1
Style: Title,DejaVu Sans,44,&H00FFFFFF,&H000000FF,&H00101828,&H78000000,-1,0,0,0,100,100,0,0,1,3.5,1.5,8,40,40,86,1
Style: TitleZH,Noto Sans CJK SC,34,&H00A8E4FF,&H000000FF,&H00101828,&H78000000,-1,0,0,0,100,100,0,0,1,2.8,1.2,8,40,40,148,1
Style: Note,Noto Sans CJK SC,20,&H00DCE6F2,&H000000FF,&H00101828,&H78000000,0,0,0,0,100,100,0,0,1,1.8,0.8,8,40,40,202,1
Style: Team,DejaVu Sans,34,&H00FFE680,&H000000FF,&H00101828,&H80000000,-1,0,0,0,100,100,0,0,1,3.0,1.2,2,36,36,240,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    if opening_title_en:
        events.append(f"Dialogue: 1,0:00:00.00,{_fmt_ass_time(opening_duration_s)},Title,,0,0,0,,{opening_title_en}")
    if platform == "douyin" and opening_title_zh:
        events.append(f"Dialogue: 1,0:00:00.00,{_fmt_ass_time(opening_duration_s)},TitleZH,,0,0,0,,{opening_title_zh}")
    if disclaimer:
        events.append(f"Dialogue: 1,0:00:00.00,{_fmt_ass_time(opening_duration_s)},Note,,0,0,0,,{disclaimer}")

    for ln in manifest.get("lines", []):
        st = _fmt_ass_time(ln["start_s"])
        et = _fmt_ass_time(ln["end_s"])
        en_txt = ln["text"].replace("\n", "\\N")
        events.append(f"Dialogue: 0,{st},{et},EN,,0,0,0,,{en_txt}")
        if ln.get("zh"):
            zh_txt = ln["zh"].replace("\n", "\\N")
            events.append(f"Dialogue: 0,{st},{et},ZH,,0,0,0,,{zh_txt}")

    if team_card:
        end_t = _fmt_ass_time(manifest.get("duration_s", 60.0))
        events.append(f"Dialogue: 2,{_fmt_ass_time(team_start_s)},{end_t},Team,,0,0,0,,{team_card}")

    return header + "\n".join(events) + "\n"


def _draw_stroked_centered(draw: ImageDraw.ImageDraw, y: int, lines: list[str], font, fill, stroke_fill, stroke_w: int, width: int, line_gap: int = 8) -> tuple[int, int]:
    y_top = y
    cur_y = y
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font, stroke_width=stroke_w)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        x = (width - tw) // 2
        draw.text((x, cur_y), ln, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)
        cur_y += th + line_gap
    return y_top, cur_y - line_gap


def render_covers(
    bg_path: Path,
    out_dir: Path,
    title_en: str,
    series_en: str,
    title_zh: str,
    series_zh: str,
) -> dict:
    """Render whale-style cover-en.jpg (strictly zero Chinese), cover-zh.jpg, and Douyin 3:4 / 4:3 crop safety preview."""
    assert_no_cjk(title_en, "cover title_en")
    assert_no_cjk(series_en, "cover series_en")

    out_dir.mkdir(parents=True, exist_ok=True)
    base = Image.open(bg_path).convert("RGB")
    if base.size != (720, 1280):
        base = base.resize((720, 1280), Image.Resampling.LANCZOS)
    w, h = base.size
    safe_top = int(h * 0.08)

    # 1. TikTok English cover
    en_img = base.copy()
    d_en = ImageDraw.Draw(en_img)
    f_en_title = load_font(56, cjk=False)
    f_en_ser = load_font(26, cjk=False)
    en_lines = wrap_text(d_en, title_en, f_en_title, w - 80)
    _, en_bot = _draw_stroked_centered(d_en, safe_top, en_lines, f_en_title, (255, 255, 255), (14, 18, 28), 5, w, 10)
    _draw_stroked_centered(d_en, en_bot + 14, [series_en], f_en_ser, (220, 240, 255), (14, 18, 28), 3, w, 4)
    cover_en = out_dir / "cover-en.jpg"
    en_img.save(cover_en, "JPEG", quality=93)

    # 2. Douyin Chinese cover
    zh_img = base.copy()
    d_zh = ImageDraw.Draw(zh_img)
    f_zh_title = load_font(58, cjk=True)
    f_zh_ser = load_font(28, cjk=True)
    zh_lines = wrap_text(d_zh, title_zh, f_zh_title, w - 80)
    zh_top, zh_bot = _draw_stroked_centered(d_zh, safe_top, zh_lines, f_zh_title, (255, 255, 255), (14, 18, 28), 5, w, 10)
    _, ser_bot = _draw_stroked_centered(d_zh, zh_bot + 14, [series_zh], f_zh_ser, (220, 240, 255), (14, 18, 28), 3, w, 4)
    cover_zh = out_dir / "cover-zh.jpg"
    zh_img.save(cover_zh, "JPEG", quality=93)

    # 3. Douyin 3:4 (720x960 centered -> y 160..1120) and 4:3 (720x540 centered -> y 370..910) crop preview
    crop_img = zh_img.copy()
    dc = ImageDraw.Draw(crop_img)
    c34_top, c34_bot = (h - 960) // 2, (h + 960) // 2
    c43_top, c43_bot = (h - 540) // 2, (h + 540) // 2
    dc.rectangle([4, c34_top, w - 5, c34_bot], outline=(0, 255, 140), width=4)
    dc.rectangle([10, c43_top, w - 11, c43_bot], outline=(255, 190, 0), width=4)
    qc_path = out_dir / "qc-cover-zh-crops.jpg"
    crop_img.save(qc_path, "JPEG", quality=90)

    warnings = []
    if zh_top < c34_top:
        warnings.append(f"Douyin centered 3:4 crop (y={c34_top}) clips top of Chinese title (y={zh_top}); drag crop box upward or lower title")
    if zh_top < c43_top:
        warnings.append(f"Douyin centered 4:3 crop (y={c43_top}) clips top of Chinese title (y={zh_top}); drag crop box upward")

    return {
        "cover_en": str(cover_en),
        "cover_zh": str(cover_zh),
        "qc_crops": str(qc_path),
        "zh_text_band_y": [zh_top, ser_bot],
        "warnings": warnings,
    }


def _run(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr}")
    return res.stderr


def assemble_dual_platform(
    segments_dir: Path,
    dry_voice: Path,
    manifest_path: Path,
    bgm_path: Path,
    out_dir: Path,
    cheat_en: Path | None = None,
    cheat_bi: Path | None = None,
    sfx_path: Path | None = None,
    opening_title_en: str = "",
    opening_title_zh: str = "",
    team_en: str = "",
    team_zh: str = "",
    cheat_window: tuple[float, float] = (10.0, 15.0),
    flash_window: tuple[float, float] = (50.0, 52.0),
    bgm_vol: float = 0.35,
) -> dict:
    """Assemble TikTok EN and Douyin bilingual masters + <=14MB upload cuts + 5 QC frames."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    dur = float(manifest.get("duration_s", 60.0))
    fade_out_start = max(0.0, dur - 2.0)
    out_dir.mkdir(parents=True, exist_ok=True)

    segs = [segments_dir / f"seg{i}.mp4" for i in range(1, 7)]
    for s in segs:
        if not s.is_file():
            raise FileNotFoundError(f"missing segment: {s}")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        # 1. Concat 6 normalized segments to silent video master
        norm_segs = []
        for idx, s in enumerate(segs, 1):
            ns = td_path / f"n{idx}.mp4"
            _run([
                "ffmpeg", "-y", "-i", str(s), "-an",
                "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=24,format=yuv420p",
                "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", str(ns),
            ])
            norm_segs.append(ns)
        clist = td_path / "segs.txt"
        clist.write_text("\n".join(f"file '{p}'" for p in norm_segs) + "\n", encoding="utf-8")
        vid_silent = td_path / "video_silent.mp4"
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", "-t", f"{dur:.3f}", str(vid_silent)])

        # 2. Mix dry voice + BGM (+ optional SFX) and 2-pass loudnorm to -16.0 LUFS
        mix_raw = td_path / "mix_raw.wav"
        if sfx_path and sfx_path.is_file():
            fc = (
                f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{dur:.3f},volume={bgm_vol},"
                f"afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start:.3f}:d=2.0[bgm];"
                f"[0:a][bgm][2:a]amix=inputs=3:duration=first:normalize=0[out]"
            )
            _run(["ffmpeg", "-y", "-i", str(dry_voice), "-i", str(bgm_path), "-i", str(sfx_path), "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", str(mix_raw)])
        else:
            fc = (
                f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{dur:.3f},volume={bgm_vol},"
                f"afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start:.3f}:d=2.0[bgm];"
                f"[0:a][bgm]amix=inputs=2:duration=first:normalize=0[out]"
            )
            _run(["ffmpeg", "-y", "-i", str(dry_voice), "-i", str(bgm_path), "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", str(mix_raw)])

        p1_err = _run(["ffmpeg", "-y", "-i", str(mix_raw), "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
        m_json = re.search(r'\{[\s\S]*?"input_i"[\s\S]*?\}', p1_err)
        mix_norm = td_path / "mix_norm.wav"
        if m_json:
            st = json.loads(m_json.group(0))
            ln_filter = (
                f"loudnorm=I=-16.0:TP=-1.5:LRA=11:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
                f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
            )
        else:
            ln_filter = "loudnorm=I=-16.0:TP=-1.5:LRA=11"
        _run(["ffmpeg", "-y", "-i", str(mix_raw), "-af", ln_filter, "-ar", "48000", "-ac", "2", str(mix_norm)])

        outputs = {}
        for plat, cs_img, team_txt in (("tiktok", cheat_en, team_en), ("douyin", cheat_bi, team_zh)):
            ass_path = td_path / f"sub-{plat}.ass"
            ass_path.write_text(
                build_ass_subtitles(
                    manifest,
                    opening_title_en=opening_title_en,
                    opening_title_zh=opening_title_zh if plat == "douyin" else "",
                    team_card=team_txt,
                    platform=plat,
                ),
                encoding="utf-8",
            )
            master_mp4 = out_dir / (f"master-{plat}-en.mp4" if plat == "tiktok" else "master-douyin.mp4")
            upload_mp4 = out_dir / (f"upload-{plat}-en.mp4" if plat == "tiktok" else "upload-douyin.mp4")
            ass_esc = str(ass_path).replace(":", "\\:")
            if cs_img and cs_img.is_file():
                enable = f"between(t,{cheat_window[0]},{cheat_window[1]})+between(t,{flash_window[0]},{flash_window[1]})"
                vf = f"[0:v][2:v]overlay=0:0:enable='{enable}',ass='{ass_esc}'[v]"
                _run(["ffmpeg", "-y", "-i", str(vid_silent), "-i", str(mix_norm), "-i", str(cs_img), "-filter_complex", vf, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(master_mp4)])
            else:
                _run(["ffmpeg", "-y", "-i", str(vid_silent), "-i", str(mix_norm), "-vf", f"ass='{ass_esc}'", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(master_mp4)])
            # <= 14 MB upload cut
            _run(["ffmpeg", "-y", "-i", str(master_mp4), "-c:v", "libx264", "-b:v", "1450k", "-maxrate", "1650k", "-bufsize", "3300k", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "128k", str(upload_mp4)])
            outputs[plat] = {
                "master": str(master_mp4),
                "upload": str(upload_mp4),
                "upload_mb": round(upload_mp4.stat().st_size / (1024 * 1024), 2),
            }

        # 5 QC frames from TikTok upload
        qc_dir = out_dir / "qc-frames"
        qc_dir.mkdir(exist_ok=True)
        qc_frames = []
        for idx, ts in enumerate((1.2, 12.0, 25.0, 45.0, 56.0), 1):
            qf = qc_dir / f"qc-{idx:02d}-{int(ts)}s.png"
            _run(["ffmpeg", "-y", "-ss", str(min(ts, max(0.5, dur - 0.5))), "-i", outputs["tiktok"]["upload"], "-frames:v", "1", str(qf)])
            qc_frames.append(str(qf))
        outputs["qc_frames"] = qc_frames
        return outputs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_cs = sub.add_parser("cheat-sheet")
    p_cs.add_argument("spec", type=Path, help="JSON spec file")
    p_cs.add_argument("--out-dir", type=Path, required=True)

    p_cov = sub.add_parser("covers")
    p_cov.add_argument("--bg", type=Path, required=True)
    p_cov.add_argument("--out-dir", type=Path, required=True)
    p_cov.add_argument("--title-en", required=True)
    p_cov.add_argument("--series-en", default="— Nova Explains Earth —")
    p_cov.add_argument("--title-zh", required=True)
    p_cov.add_argument("--series-zh", default="— 冷知识科普 —")

    p_asm = sub.add_parser("assemble")
    p_asm.add_argument("--segments-dir", type=Path, required=True)
    p_asm.add_argument("--dry-voice", type=Path, required=True)
    p_asm.add_argument("--manifest", type=Path, required=True)
    p_asm.add_argument("--bgm", type=Path, required=True)
    p_asm.add_argument("--out-dir", type=Path, required=True)
    p_asm.add_argument("--cheat-en", type=Path, default=None)
    p_asm.add_argument("--cheat-bi", type=Path, default=None)
    p_asm.add_argument("--sfx", type=Path, default=None)
    p_asm.add_argument("--opening-title-en", default="")
    p_asm.add_argument("--opening-title-zh", default="")
    p_asm.add_argument("--team-en", default="")
    p_asm.add_argument("--team-zh", default="")

    args = ap.parse_args()
    try:
        if args.cmd == "cheat-sheet":
            spec = json.loads(args.spec.read_text(encoding="utf-8"))
            r_en = render_cheat_sheet(spec, args.out_dir / "cheat-sheet-en.png", bilingual=False)
            r_bi = render_cheat_sheet(spec, args.out_dir / "cheat-sheet-bilingual.png", bilingual=True)
            print(json.dumps({"en": r_en, "bilingual": r_bi}, ensure_ascii=False, indent=2))
        elif args.cmd == "covers":
            res = render_covers(args.bg, args.out_dir, args.title_en, args.series_en, args.title_zh, args.series_zh)
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.cmd == "assemble":
            res = assemble_dual_platform(
                args.segments_dir, args.dry_voice, args.manifest, args.bgm, args.out_dir,
                args.cheat_en, args.cheat_bi, args.sfx,
                args.opening_title_en, args.opening_title_zh, args.team_en, args.team_zh,
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
