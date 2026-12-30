#!/usr/bin/env python3
"""Assemble segment prompt from locked cards and profiles registry; agent fills variables only."""
import argparse
import json
import re
import sys
from pathlib import Path

from profiles import resolve_heroine, resolve_voice

FORBIDDEN = ["男人", "男声", "男性", "Dacey", "半音", "AI生成标注", "左上角", "black panel", "大黑块", "空白面板"]
FIXED = """禁止背景音乐，禁止字幕，禁止烧录AI生成标注，100%电影实拍原生画面，严禁3D或CG塑料感。竖屏9:16。
参考图顺序：①双人标尺图1.12 ②Nova三视图 ③女主三视图 ④本段首帧。
Nova, an adult female alien science officer in a silver-grey uniform, original grey-blue alien design, same face and outfit in every shot.
The Earth woman, an adult Asian woman in beige homewear, same face, hairstyle, age and outfit in every shot.
Nova is noticeably taller than the woman: Nova's height is 1.12x hers, about half a head taller, the top of the woman's head reaches Nova's nose-to-eye level. Same ground plane, keep this height difference in every shot.
Nova speaks in a calm adult female voice, steady declarative tone, medium-low pitch around 189 Hz, no echo, no robotic effect. The Earth woman speaks in a brighter Asian female voice with upward questioning intonation. Two clearly different female voices."""


def assemble(scene, action, scale, camera, dialogue, heroine="v4", voice_profile=None):
    blob = " ".join([scene, action, scale, camera, dialogue])
    bad = [w for w in FORBIDDEN if w.lower() in blob.lower()]
    bad += re.findall(r"\b(?:male voice|man|men|male)\b", blob, re.I)
    if bad:
        raise ValueError("forbidden variable: " + ", ".join(bad))
    if scale not in ("Macro", "Transition", "Micro", "Return"):
        raise ValueError("scale must be Macro/Transition/Micro/Return")
    h = resolve_heroine(heroine)
    fixed = FIXED.replace("an adult Asian woman in beige homewear", h["descriptor"])
    fixed = fixed.replace("③女主三视图", "③characters/" + h["ref_image"])
    if h.get("height_ref") and h["height_ref"] != "双人标尺图1.12":
        fixed = fixed.replace("①双人标尺图1.12", "①" + h["height_ref"])
    if voice_profile:
        v = resolve_voice(voice_profile)
        fixed = fixed.replace(
            "Nova speaks in a calm adult female voice, steady declarative tone, medium-low pitch around 189 Hz, no echo, no robotic effect. The Earth woman speaks in a brighter Asian female voice with upward questioning intonation.",
            f"{v['nova_prompt_desc']} {v['heroine_prompt_desc']}",
        )
    elif h.get("voice_desc"):
        fixed = fixed.replace("a brighter Asian female voice with upward questioning intonation", h["voice_desc"])
    return f"{fixed}\n【尺度】{scale}\n【场景】{scene}\n【镜头】{camera}\n【动作】{action}\n【台词】{dialogue}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("scene", "action", "scale", "camera", "dialogue"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--project", type=Path, help="episode project.json")
    ap.add_argument("--heroine", help="override heroine profile id")
    ap.add_argument("--voice-profile", help="override voice profile id")
    a = ap.parse_args()
    try:
        proj = json.loads(a.project.read_text(encoding="utf-8")) if a.project else {}
        profile = a.heroine or proj.get("heroine_profile", "v4")
        v_profile = a.voice_profile or proj.get("voice_profile")
        print(assemble(a.scene, a.action, a.scale, a.camera, a.dialogue, profile, v_profile))
    except ValueError as e:
        print("FAIL", e)
        sys.exit(1)
