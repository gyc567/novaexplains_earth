#!/usr/bin/env python3
"""Assemble segment prompt from locked cards, profiles registry, and optional shot-spec.json."""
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

TEXT_FREE_CLAUSE = (
    "STRICT TEXT-FREE FRAME: no readable text, no captions, no titles, no subtitles, "
    "no UI overlays, no watermarks, no burned-in AI生成 label — all graphics and cheat sheets are added in post-production."
)

SAFE_CAMERA_LOCK = (
    "CAMERA LOCK: single gentle motion only (static tripod or slow steady push-in); "
    "no chaotic zooms, no whip pans, no fast 360-degree spins."
)


def _check_forbidden(blob: str) -> None:
    bad = [w for w in FORBIDDEN if w.lower() in blob.lower()]
    bad += re.findall(r"\b(?:male voice|man|men|male)\b", blob, re.I)
    if bad:
        raise ValueError("forbidden variable: " + ", ".join(bad))


def _apply_profile_fixed(heroine: str = "v4", voice_profile: str | None = None) -> tuple[str, dict]:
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
    return fixed, h


def build_reference_stack(
    heroine: str = "v4",
    include_prev_last_frame: bool = False,
    prev_frame_label: str = "prev-seg-last-frame.jpg",
    include_firstframe: bool = False,
    firstframe_label: str = "current-seg-firstframe.jpg",
) -> list[str]:
    """Return ordered, non-conflicting reference-image stack capped at max 4 refs."""
    h = resolve_heroine(heroine)
    height_ref = h.get("height_ref", "characters/nova-heroine-height-scale-1.12.jpg")
    stack = [
        "characters/alien-three-view.jpg",
        f"characters/{h['ref_image']}",
        height_ref,
    ]
    if include_firstframe:
        stack.append(firstframe_label)
    elif include_prev_last_frame:
        stack.append(prev_frame_label)
    return stack[:4]


def assemble(scene, action, scale, camera, dialogue, heroine="v4", voice_profile=None):
    blob = " ".join([scene, action, scale, camera, dialogue])
    _check_forbidden(blob)
    if scale not in ("Macro", "Transition", "Micro", "Return"):
        raise ValueError("scale must be Macro/Transition/Micro/Return")
    fixed, _ = _apply_profile_fixed(heroine, voice_profile)
    return f"{fixed}\n【尺度】{scale}\n【场景】{scene}\n【镜头】{camera}\n【动作】{action}\n【台词】{dialogue}"


def build_aligned_firstframe_prompt(seg_spec: dict, heroine: str = "v4") -> str:
    """Build a script-aligned, text-free, anti-gacha first-frame prompt from a shot-spec segment."""
    h = resolve_heroine(heroine)
    blocking = seg_spec.get("blocking") or {}
    nova_side = blocking.get("nova_side", "LEFT")
    heroine_side = blocking.get("heroine_side", "RIGHT")
    height_ratio = blocking.get("nova_height_ratio", 1.12)

    cont = seg_spec.get("continuity") or {}
    anchor_prev = bool(cont.get("anchor_prev_last_frame"))
    seg_num = seg_spec.get("segment", 1)
    ref_stack = seg_spec.get("reference_stack") or build_reference_stack(
        heroine=heroine,
        include_prev_last_frame=anchor_prev,
        prev_frame_label=f"continuity/seg{max(1, seg_num - 1)}-last-frame.jpg",
    )
    if len(ref_stack) > 4:
        ref_stack = ref_stack[:4]

    spoken = seg_spec.get("spoken_lines") or []
    spoken_summary = " | ".join(
        f"{ln.get('id', '')} {ln.get('speaker', '')}: \"{ln.get('en', '')}\"" for ln in spoken
    )
    must_show = seg_spec.get("must_show") or []
    must_not = seg_spec.get("must_not_show") or []
    safe_notes = seg_spec.get("safe_choreography_notes") or []
    framing = seg_spec.get("framing_rules") or {}

    headroom_clause = (
        f"Leave >= {framing['cover_headroom_min_pct']}% clean sky/background headroom above Nova's head for cover & Douyin 3:4/4:3 crop safety; no head cropping."
        if framing.get("cover_headroom_min_pct")
        else "Keep full heads and key props comfortably inside 9:16 safe margins; no head cropping."
    )

    lines = [
        f"[FIRST FRAME | {seg_spec.get('id', f'seg{seg_num}')} | {seg_spec.get('scale', 'Macro')} | 9:16 Live-Action Film Still]",
        "REFERENCE STACK (ordered, max 4 non-conflicting refs): "
        + " -> ".join(f"({i + 1}) {r}" for i, r in enumerate(ref_stack)),
        f"IDENTITY & HEIGHT LOCK: Nova (female alien science officer in silver-grey uniform, grey-blue alien design) stands on the {nova_side}; "
        f"the Earth woman ({h['descriptor']}) stands on the {heroine_side}. "
        f"Same ground plane; Nova is {height_ratio:.2f}x the woman's height (about half a head taller).",
        f"SCENE & FRAMING: {seg_spec.get('scene', seg_spec.get('scene_title', ''))}. {headroom_clause}",
        f"SPOKEN COPY CONTEXT: {spoken_summary}",
        "MUST SHOW (locked to copy): " + "; ".join(must_show),
        f"CONTINUITY IN: {cont.get('from_prev_end_state', 'Maintain identical face, hair, outfit, lighting.')}",
    ]
    if safe_notes:
        lines.append("SAFE CHOREOGRAPHY: " + " ".join(safe_notes))
    lines.append(TEXT_FREE_CLAUSE)
    if must_not:
        lines.append("MUST NOT SHOW: " + "; ".join(must_not))

    out = "\n".join(lines)
    _check_forbidden(seg_spec.get("scene", "") + " " + seg_spec.get("main_action", ""))
    return out


def build_aligned_video_prompt(seg_spec: dict, heroine: str = "v4", voice_profile: str | None = None) -> str:
    """Build a script-aligned, beat-timed 10s video prompt from a shot-spec segment."""
    fixed, _ = _apply_profile_fixed(heroine, voice_profile)
    blocking = seg_spec.get("blocking") or {}
    nova_side = blocking.get("nova_side", "LEFT")
    heroine_side = blocking.get("heroine_side", "RIGHT")
    seg_num = seg_spec.get("segment", 1)
    ff_label = f"firstframes/ff{seg_num}.jpg"
    ref_stack = build_reference_stack(
        heroine=heroine,
        include_firstframe=True,
        firstframe_label=ff_label,
    )

    beats = seg_spec.get("beat_timeline") or []
    beat_lines = []
    for b in beats[:3]:
        s_t = b.get("start_s", 0.0)
        e_t = b.get("end_s", 10.0)
        spk = b.get("speaker", "Nova")
        act = b.get("visual_action", "")
        beat_lines.append(f"  - {s_t:.1f}s-{e_t:.1f}s [{spk} speaking]: {act}")

    spoken = seg_spec.get("spoken_lines") or []
    dialogue_lines = " / ".join(
        f"{ln.get('speaker', '')} ({ln.get('start_s', '')}-{ln.get('end_s', '')}s): \"{ln.get('en', '')}\""
        for ln in spoken
    )
    must_show = seg_spec.get("must_show") or []
    must_not = seg_spec.get("must_not_show") or []
    safe_notes = seg_spec.get("safe_choreography_notes") or []
    cont = seg_spec.get("continuity") or {}

    camera_raw = seg_spec.get("camera", "static")
    camera_line = f"{camera_raw} — {SAFE_CAMERA_LOCK}"

    parts = [
        fixed,
        f"REFERENCE STACK (max 4 refs): " + " -> ".join(f"({i + 1}) {r}" for i, r in enumerate(ref_stack)),
        f"BLOCKING LOCK: Nova on {nova_side}, Earth woman on {heroine_side}, same ground plane, Nova = {blocking.get('nova_height_ratio', 1.12):.2f}x height.",
        f"【尺度】{seg_spec.get('scale', 'Macro')}",
        f"【场景】{seg_spec.get('scene', seg_spec.get('scene_title', ''))}",
        f"【镜头】{camera_line}",
        "【节拍时间轴（严格对齐台词秒数，最多3拍）】\n" + "\n".join(beat_lines),
        f"【台词】{dialogue_lines}",
        "【必现要素】" + "; ".join(must_show),
        f"【收尾衔接】{cont.get('to_next_start_state', 'Hold steady ending frame.')}",
    ]
    if safe_notes:
        parts.append("【安全动作改写】" + " ".join(safe_notes))
    parts.append(TEXT_FREE_CLAUSE)
    if must_not:
        parts.append("【严禁漂移】" + "; ".join(must_not))

    out = "\n".join(parts)
    _check_forbidden(seg_spec.get("scene", "") + " " + seg_spec.get("main_action", ""))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("scene", "action", "scale", "camera", "dialogue"):
        ap.add_argument("--" + k, required=False)
    ap.add_argument("--project", type=Path, help="episode project.json")
    ap.add_argument("--heroine", help="override heroine profile id")
    ap.add_argument("--voice-profile", help="override voice profile id")
    ap.add_argument("--shot-spec", type=Path, help="shot-spec.json generated by shot_plan.py")
    ap.add_argument("--segment", type=int, help="segment number 1-6 when using --shot-spec")
    ap.add_argument("--mode", choices=["firstframe", "video", "both"], default="both")
    a = ap.parse_args()
    try:
        proj = json.loads(a.project.read_text(encoding="utf-8")) if a.project else {}
        if a.shot_spec:
            spec = json.loads(a.shot_spec.read_text(encoding="utf-8"))
            profile = a.heroine or proj.get("heroine_profile") or spec.get("heroine_profile", "v4")
            v_profile = a.voice_profile or proj.get("voice_profile") or spec.get("voice_profile")
            segs = spec.get("segments", [])
            if a.segment is not None:
                segs = [s for s in segs if s.get("segment") == a.segment]
                if not segs:
                    raise ValueError(f"segment {a.segment} not found in {a.shot_spec}")
            for seg in segs:
                if a.mode in ("firstframe", "both"):
                    print(build_aligned_firstframe_prompt(seg, heroine=profile))
                    print()
                if a.mode in ("video", "both"):
                    print(build_aligned_video_prompt(seg, heroine=profile, voice_profile=v_profile))
                    print()
        else:
            missing = [k for k in ("scene", "action", "scale", "camera", "dialogue") if not getattr(a, k)]
            if missing:
                ap.error("missing required arguments (or pass --shot-spec): " + ", ".join("--" + k for k in missing))
            profile = a.heroine or proj.get("heroine_profile", "v4")
            v_profile = a.voice_profile or proj.get("voice_profile")
            print(assemble(a.scene, a.action, a.scale, a.camera, a.dialogue, profile, v_profile))
    except ValueError as e:
        print("FAIL", e)
        sys.exit(1)
