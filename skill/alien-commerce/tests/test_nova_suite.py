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


# --- Anti-Gacha & Script-to-Visual Alignment (shot_plan / prompt_assemble / gate_check) ---

from shot_plan import build_shot_spec, validate_shot_spec
from prompt_assemble import (
    build_aligned_firstframe_prompt,
    build_aligned_video_prompt,
    build_reference_stack,
)
from gate_check import check_shot_alignment


SAMPLE_6SEG_SCRIPT = """## 文案（60 秒，6 段）

Seg1 0–10s [Macro 后院草地：天降铁锅]（22 词）
女主: "Dish soap ruins cast iron?" [L01 | 0.50–2.30s | 预计 1.80s | 5 词]
中文：洗洁精会毁铁锅吗？
Nova: "No, quick dish soap won't strip seasoned iron." [L02 | 3.00–6.60s | 预计 3.60s | 8 词]
中文：不会，快速用洗洁精洗不掉油膜。
动作卡：scale=Macro；camera=static；scene=美国家庭后院草地，双人全身同框；唯一主动作=黑色铸铁锅从天上砸落草地，Nova单手拎起铁锅。
画面：起始第一帧看到黑色铸铁锅砸落草地，无洗洁精瓶。

Seg2 10–20s [Transition 厨房推入微观锅面]（20 词）
Nova: "Screenshot this cheat sheet." [L03 | 10.05–13.00s | 预计 2.95s | 4 词]
中文：截图存下速查表。
女主: "Is seasoning just leftover grease?" [L04 | 13.36–16.00s | 预计 2.64s | 5 词]
中文：油膜只是残油吗？
动作卡：scale=Transition；camera=push-in；scene=明亮厨房，台面上的黑色铸铁锅；唯一主动作=镜头推入锅面微观剖面。

Seg3 20–30s [Micro 旧肥皂与现代洗洁精对照]（20 词）
Nova: "Modern dish soap is gentle on seasoning." [L05 | 20.05–24.00s | 预计 3.95s | 7 词]
中文：现代洗洁精很温和。
动作卡：scale=Micro；camera=static；scene=微观锅面剖面；唯一主动作=展示肥皂与温和洗洁精对比。

Seg4 30–40s [Return 厨房水槽：手洗]（20 词）
Nova: "Wash with warm water and a soft sponge." [L06 | 30.05–34.00s | 预计 3.95s | 8 词]
中文：温水和海绵手洗。
动作卡：scale=Return；camera=static；scene=明亮厨房水槽；唯一主动作=用海绵在温水下轻洗铁锅。

Seg5 40–50s [Macro 厨房台面：薄涂油]（20 词）
Nova: "Dry with a towel and rub a thin coat of oil." [L07 | 40.05–45.00s | 预计 4.95s | 11 词]
中文：擦干后薄涂一层油。
动作卡：scale=Macro；camera=static；scene=明亮厨房台面；唯一主动作=用毛巾擦干并薄涂油。

Seg6 50–60s [Return 回到开场庭院：站队]（20 词）
Nova: "Team soap or water only?" [L08 | 50.05–53.50s | 预计 3.45s | 5 词]
中文：你站洗洁精还是清水？
动作卡：scale=Return；camera=static；scene=美国家庭后院草地；唯一主动作=双人同框结尾站队。
"""


def test_shot_plan_build_and_validate_with_manifest(tmp_path):
    script = tmp_path / "script-draft.md"
    script.write_text(SAMPLE_6SEG_SCRIPT, encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "episode": "ep-test-iron",
        "lines": [
            {"id": "L01", "start_s": 0.5, "end_s": 2.24, "zh": "洗洁精会毁铁锅吗？"},
            {"id": "L02", "start_s": 3.0, "end_s": 6.75, "zh": "不会，快速用洗洁精洗不掉油膜。"},
        ],
    }), encoding="utf-8")

    spec = build_shot_spec(script, manifest_path=manifest, heroine="western-mature", voice_profile="nova-hollie-emma")
    assert spec["episode"] == "ep-test-iron"
    assert len(spec["segments"]) == 6
    # Manifest timestamps merged into seg1
    assert spec["segments"][0]["spoken_lines"][0]["end_s"] == 2.24
    # Seg1 enforces >= 22% headroom & detects falling skillet safe choreography rewrite
    assert spec["segments"][0]["framing_rules"]["cover_headroom_min_pct"] >= 22
    assert len(spec["segments"][0]["safe_choreography_notes"]) >= 1
    # Continuity anchor enabled for same-scene kitchen seg4 -> seg5
    assert spec["segments"][4]["continuity"]["anchor_prev_last_frame"] is True
    assert len(spec["segments"][4]["reference_stack"]) <= 4
    # Clean validation pass
    assert validate_shot_spec(spec) == []


def test_shot_plan_validate_catches_gacha_and_drift_violations(tmp_path):
    script = tmp_path / "script-draft.md"
    script.write_text(SAMPLE_6SEG_SCRIPT, encoding="utf-8")
    spec = build_shot_spec(script, heroine="western-mature")

    # 1. >3 beats per 10s
    bad_beats = json.loads(json.dumps(spec))
    bad_beats["segments"][0]["beat_timeline"].extend([
        {"beat": 3, "start_s": 6.0, "end_s": 8.0, "speaker": "Nova", "visual_action": "extra"},
        {"beat": 4, "start_s": 8.0, "end_s": 10.0, "speaker": "Heroine", "visual_action": "chaos"},
    ])
    assert any(">3" in e for e in validate_shot_spec(bad_beats))

    # 2. Positive AI-text rendering request (while negative "no readable text" is allowed)
    bad_text = json.loads(json.dumps(spec))
    bad_text["segments"][1]["firstframe_prompt"] = "Show title overlay and render text on screen"
    assert any("text-free frame rule" in e for e in validate_shot_spec(bad_text))

    ok_neg_text = json.loads(json.dumps(spec))
    ok_neg_text["segments"][1]["firstframe_prompt"] = "Clean kitchen frame, no readable text, no UI overlays, no watermarks."
    assert validate_shot_spec(ok_neg_text) == []

    # 3. Missing must_show
    bad_must = json.loads(json.dumps(spec))
    bad_must["segments"][2]["must_show"] = []
    assert any("missing must_show" in e for e in validate_shot_spec(bad_must))

    # 4. Unannounced blocking swap
    bad_swap = json.loads(json.dumps(spec))
    bad_swap["segments"][2]["blocking"]["nova_side"] = "RIGHT"
    bad_swap["segments"][2]["blocking"]["heroine_side"] = "LEFT"
    assert any("swapped Nova/Heroine" in e for e in validate_shot_spec(bad_swap))

    # 5. High-failure physics without safe choreography notes
    bad_phys = json.loads(json.dumps(spec))
    bad_phys["segments"][0]["safe_choreography_notes"] = []
    assert any("high-failure physics" in e for e in validate_shot_spec(bad_phys))

    # 6. Gacha budget exceeded & missing retry_log
    bad_budget = json.loads(json.dumps(spec))
    bad_budget["segments"][0]["gacha_budget"]["firstframe_attempts"] = 3
    bad_budget["segments"][0]["gacha_budget"]["video_attempts"] = 2
    errs = validate_shot_spec(bad_budget)
    assert any("firstframe_attempts (3) exceeds" in e for e in errs)
    assert any("video_attempts (2) exceeds" in e for e in errs)
    assert any("retry_log" in e for e in errs)


def test_prompt_assemble_aligned_and_gate_check_shot_alignment(tmp_path):
    script = tmp_path / "script-draft.md"
    script.write_text(SAMPLE_6SEG_SCRIPT, encoding="utf-8")
    spec = build_shot_spec(script, heroine="western-mature", voice_profile="nova-hollie-emma")
    spec_path = tmp_path / "shot-spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    # Aligned first-frame & video prompt assembly
    ff_prompt = build_aligned_firstframe_prompt(spec["segments"][0], heroine="western-mature")
    assert "STRICT TEXT-FREE FRAME" in ff_prompt
    assert "LEFT" in ff_prompt and "RIGHT" in ff_prompt
    assert "1.12x" in ff_prompt
    assert "MUST SHOW" in ff_prompt
    assert ">= 22%" in ff_prompt

    vid_prompt = build_aligned_video_prompt(spec["segments"][0], heroine="western-mature", voice_profile="nova-hollie-emma")
    assert "CAMERA LOCK" in vid_prompt
    assert "STRICT TEXT-FREE FRAME" in vid_prompt
    assert "节拍时间轴" in vid_prompt
    assert "British adult female voice" in vid_prompt

    stack = build_reference_stack(heroine="western-mature", include_prev_last_frame=True)
    assert len(stack) == 4

    # Gate check passes valid shot-spec
    assert check_shot_alignment(spec_path, script) == []

    # Gate check catches budget violation
    spec["segments"][3]["gacha_budget"]["firstframe_attempts"] = 4
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    errs = check_shot_alignment(spec_path, script)
    assert any("exceeds gacha budget" in e for e in errs)
