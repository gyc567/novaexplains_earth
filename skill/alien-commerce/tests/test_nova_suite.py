"""Comprehensive pytest suite for Nova P0 + P1 + P2 toolchain upgrade."""
import json
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from alien_check import check_nova
from episode_init import init_episode
from gate_check import check, evaluate
from image_qc import check_image, pad_turnaround
from post_production import build_ass_subtitles, render_cheat_sheet, render_covers
from profiles import (
    known_genre_ids,
    known_heroine_ids,
    known_voice_ids,
    resolve_genre,
    resolve_heroine,
    resolve_voice,
)
from prompt_assemble import assemble
from publish_pack import extract_copy, stage_package
from voice_audition import build_audition_plan
from voice_studio import build_timeline, choose_rate_pct, parse_script_dialogue


# --- P0: Registry + Prompt Assemble + Gate Check ---

def test_profiles_registry_loads_and_resolves_aliases():
    assert {"v4", "next", "western-mature", "western-mature-cast-iron"} <= known_heroine_ids()
    assert {"nova-hollie-emma", "nova-jenny-aria"} <= known_voice_ids()
    assert {"science", "satire"} <= known_genre_ids()

    wm = resolve_heroine("western-mature")
    assert wm["id"] == "western-mature"
    assert resolve_heroine("western-mature-cast-iron")["id"] == "western-mature"
    assert resolve_voice()["id"] == "nova-hollie-emma"
    assert resolve_genre("satire")["require_fictional_disclaimer"] is True


def test_prompt_assemble_western_mature_no_asian_leak():
    out = assemble(
        scene="backyard lawn",
        action="Nova picks up skillet",
        scale="Macro",
        camera="static",
        dialogue="Dish soap ruins cast iron?",
        heroine="western-mature",
        voice_profile="nova-hollie-emma",
    )
    assert "Asian woman" not in out
    assert "Western woman" in out
    assert "heroine-western-mature-three-view-v2.jpg" in out
    assert "nova-western-mature-height-scale-1.12.jpg" in out
    assert "British adult female voice" in out


def test_gate_check_supports_western_heroine_native_voice_and_satire(tmp_path):
    ep_dir = init_episode(
        tmp_path,
        episode="ep-satire-demo",
        title="Stop Friends Outsmarting You",
        heroine="western-mature",
        voice_profile="nova-hollie-emma",
        genre="satire",
    )
    proj = json.loads((ep_dir / "project.json").read_text(encoding="utf-8"))
    # Topic stage should pass check cleanly with native voice & western-mature
    assert check(proj) == []
    # Native voice allows nova_f0_hz=None even at voice/firstframe stage
    proj["state"] = "firstframe"
    proj["confirmations"]["script"] = True
    for st in ("topic", "script", "voice"):
        proj["evidence"][st] = "checked"
        for k in proj["reviews"][st]:
            proj["reviews"][st][k] = "reviewed"
    proj["qc"]["speech_rate_wps"] = [2.8, 2.9]
    proj["qc"]["nova_f0_hz"] = None
    assert check(proj) == []


# --- P0: Voice Audition & Voice Studio ---

def test_voice_audition_plan_dry_run(tmp_path):
    plan = build_audition_plan(tmp_path / "aud", "nova-hollie-emma")
    assert len(plan["samples"]) == 6
    assert plan["seg1_demo"]["nova_voice"] == "en-GB-HollieNeural"
    assert plan["seg1_demo"]["heroine_voice"] == "en-US-EmmaMultilingualNeural"


def test_voice_studio_parse_rate_and_timeline():
    sample_md = """
Seg1 0-10s [Macro]
女主: "Dish soap ruins cast iron?" [L01 | 0.50-2.30s | 5 词]
中文：洗洁精会毁铁锅吗？
Nova: "No, one quick wash with soap won't strip seasoned iron." [L02 | 3.00-6.60s]
中文：不会，快速用洗洁精洗不掉油膜。
"""
    parsed = parse_script_dialogue(sample_md)
    assert len(parsed) == 2
    assert parsed[0]["speaker"] == "heroine"
    assert parsed[0]["words"] == 5
    assert parsed[0]["zh"] == "洗洁精会毁铁锅吗？"
    assert parsed[1]["speaker"] == "nova"

    # Rate calibration: slow 5-word line taking 2.5s (2.0 wps) needs positive speed-up
    assert choose_rate_pct(5, 2.5) > 0
    # Already inside [2.6, 3.1] and <= max_dur -> 0
    assert choose_rate_pct(5, 1.8, max_dur_s=2.4) == 0

    measured = [
        dict(parsed[0], dur_s=1.80),
        dict(parsed[1], dur_s=3.60),
    ]
    tl = build_timeline(measured, opening_sfx_sec=0.50, gap_sec=0.32, target_total_s=60.0)
    assert tl["qc_pass"] is True
    assert tl["lines"][0]["start_s"] == 0.5
    assert tl["lines"][0]["end_s"] == 2.3
    assert tl["lines"][1]["start_s"] == 2.62
    assert tl["duration_s"] == 60.0


# --- P0: Post-Production (Cheat Sheet, ASS Subtitles, Covers) ---

def test_cheat_sheet_renders_en_and_bilingual_and_blocks_cjk_in_en(tmp_path):
    spec = {
        "title_en": "CAST IRON CLEANING CHEAT SHEET",
        "title_zh": "铸铁锅清洗速查表",
        "subtitle_en": "Well-seasoned bare cast iron only",
        "subtitle_zh": "仅适用于已开锅普通铸铁锅",
        "rows": [
            {"label_en": "1. Mild Dish Soap", "detail_en": "Safe for a quick hand wash.", "label_zh": "少量温和洗洁精", "detail_zh": "快速手洗安全", "accent": "ok"},
            {"label_en": "2. No Soaking", "detail_en": "Lingering water causes rust.", "label_zh": "别泡水", "detail_zh": "久湿易生锈", "accent": "warn"},
            {"label_en": "3. No Dishwasher", "detail_en": "Harsh cycles strip seasoning.", "label_zh": "别进洗碗机", "detail_zh": "可能去掉油膜", "accent": "danger"},
        ],
        "footer_en": "Dry completely + wipe on a thin coat of oil.",
        "footer_zh": "彻底擦干 + 薄薄抹一层油",
    }
    r_en = render_cheat_sheet(spec, tmp_path / "en.png", bilingual=False)
    r_bi = render_cheat_sheet(spec, tmp_path / "bi.png", bilingual=True)
    assert Path(r_en["path"]).is_file() and r_en["within_55pct"]
    assert Path(r_bi["path"]).is_file() and r_bi["within_65pct"]

    bad_spec = dict(spec, title_en="CAST IRON 铸铁锅")
    with pytest.raises(ValueError, match="English-only"):
        render_cheat_sheet(bad_spec, tmp_path / "bad.png", bilingual=False)


def test_ass_subtitles_and_covers_with_crop_warnings(tmp_path):
    manifest = {
        "duration_s": 60.0,
        "lines": [
            {"start_s": 0.5, "end_s": 2.3, "text": "Dish soap ruins\ncast iron?", "zh": "洗洁精会毁铁锅吗？"}
        ],
    }
    ass = build_ass_subtitles(
        manifest,
        opening_title_en="CAN YOU WASH CAST IRON WITH SOAP?",
        team_card="TEAM SOAP vs TEAM WATER ONLY",
        platform="tiktok",
    )
    assert "Dish soap ruins\\Ncast iron?" in ass
    assert "AI生成" not in ass
    with pytest.raises(ValueError, match="English-only"):
        build_ass_subtitles(manifest, opening_title_en="铸铁锅", platform="tiktok")

    bg = tmp_path / "bg.jpg"
    Image.new("RGB", (720, 1280), (70, 130, 190)).save(bg, "JPEG")
    res = render_covers(
        bg, tmp_path / "covers",
        title_en="CAN YOU WASH CAST IRON WITH SOAP?",
        series_en="— Nova Explains Earth —",
        title_zh="铸铁锅到底能不能用洗洁精洗？",
        series_zh="— 冷知识科普 —",
    )
    assert Path(res["cover_en"]).is_file()
    assert Path(res["cover_zh"]).is_file()
    assert Path(res["qc_crops"]).is_file()
    assert any("3:4" in w for w in res["warnings"])


# --- P1: Enhanced alien_check & Image QC ---

def test_alien_check_strict_v4_and_satire():
    satire_ok = """
# STOP FRIENDS OUTSMARTING YOU?
虚构娱乐内容，请勿当真。Nova 身高为女主的 1.12 倍。速查表 10-15秒展示。
Seg1
女主: "How do I stop friends outsmarting me?"
中文：怎么防止朋友比我聪明？
Nova: "Screenshot this cheat sheet and comment your team!"
中文：截图保存，评论区站队！
"""
    errs, _ = check_nova(satire_ok, genre="satire", strict_v4=True)
    assert errs == []

    # Chinese line > 16 chars fails strict_v4
    bad_zh = satire_ok + "\n中文：这是一条超过十六个字而且非常非常长的中文字幕测试！\n"
    errs2, _ = check_nova(bad_zh, genre="satire", strict_v4=True)
    assert any("v4 zh-sub line" in e for e in errs2)

    # Late cheat sheet > 15.25s fails strict_v4
    late_cs = satire_ok.replace("10-15秒", "41-50秒")
    errs3, _ = check_nova(late_cs, genre="satire", strict_v4=True)
    assert any("cheat-sheet reveal" in e for e in errs3)


def test_image_qc_turnaround_height_ref_and_padding(tmp_path):
    # Tight turnaround (only 2px top margin -> warns)
    tight = tmp_path / "tight.jpg"
    im = Image.new("RGB", (800, 600), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([100, 2, 700, 595], fill=(40, 80, 120))
    im.save(tight, "JPEG")
    rep = check_image(tight, mode="turnaround")
    assert rep["pass"] is False
    assert any("top margin" in w for w in rep["warnings"])

    padded = tmp_path / "padded.jpg"
    pad_turnaround(tight, padded, scale=0.86)
    rep2 = check_image(padded, mode="turnaround")
    assert rep2["pass"] is True

    # Two-figure 1.12x height-scale ref
    href = tmp_path / "href.jpg"
    him = Image.new("RGB", (800, 1000), (255, 255, 255))
    hd = ImageDraw.Draw(him)
    # Left figure (Nova): height 560 (y=340..899); Right figure (Heroine): height 500 (y=400..899) -> 560/500 = 1.1200x
    hd.rectangle([120, 340, 280, 899], fill=(80, 110, 160))
    hd.rectangle([520, 400, 680, 899], fill=(180, 120, 90))
    him.save(href, "JPEG")
    hrep = check_image(href, mode="height-ref")
    assert hrep["pass"] is True
    assert hrep["height_ratio"]["within_110_114"] is True
    assert hrep["height_ratio"]["foot_alignment_diff_px"] <= 2


# --- P2: Publish Packager ---

def test_publish_pack_validates_and_stages_8_files(tmp_path):
    script = tmp_path / "script-draft.md"
    script.write_text("""
**TikTok 文案：**
CAN YOU WASH CAST IRON WITH SOAP? Comment your team! #castiron

**TikTok 置顶评论草稿：**
Team Soap or Team Water Only? Comment your team!

**抖音中文文案草稿：**
铸铁锅到底能不能用洗洁精洗？评论区站队。#铸铁锅

**抖音站队评论草稿：**
你站洗洁精队还是清水队？
""", encoding="utf-8")
    copied = extract_copy(script.read_text(encoding="utf-8"))
    assert len(copied) == 4

    # Create dummy media files under 14MB
    tt = tmp_path / "tt.mp4"
    dy = tmp_path / "dy.mp4"
    ce = tmp_path / "ce.jpg"
    cz = tmp_path / "cz.jpg"
    for p in (tt, dy, ce, cz):
        p.write_bytes(b"0" * 1024)

    pkg_dir = tmp_path / "pkg"
    m = stage_package(script, pkg_dir, tt, dy, ce, cz, episode_slug="cast-iron")
    assert m["file_count"] == 8
    assert (pkg_dir / "manifest.sha256.json").is_file()

    # Filename tail leak fails loudly
    bad_script = tmp_path / "bad.md"
    bad_script.write_text(script.read_text(encoding="utf-8").replace("#castiron", "#castiron upload-tiktok-en.mp4"), encoding="utf-8")
    with pytest.raises(ValueError, match="filename tail"):
        extract_copy(bad_script.read_text(encoding="utf-8"))

    # Chinese in TikTok caption fails loudly
    bad_cjk = tmp_path / "bad_cjk.md"
    bad_cjk.write_text(script.read_text(encoding="utf-8").replace("#castiron", "#castiron 铸铁锅"), encoding="utf-8")
    with pytest.raises(ValueError, match="Chinese characters"):
        extract_copy(bad_cjk.read_text(encoding="utf-8"))
