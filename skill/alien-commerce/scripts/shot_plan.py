#!/usr/bin/env python3
"""Script-to-Visual Alignment Contract & Anti-Gacha Validator for Nova episodes.

Maps script-draft.md (+ optional voice/manifest.json) into a deterministic
shot-spec.json locking:
- exact spoken lines & timestamps per 10s segment
- 2-3 timed visual beats tied to who speaks & what concrete prop/action is mentioned
- must_show visual anchors & must_not_show negative guardrails
- explicit LEFT/RIGHT spatial blocking & 1.12x height anchor
- cross-segment continuity & max 3-4 reference-image stack
- safe choreography rewrites for high-failure physics
- gacha attempt budget (<=2 firstframe, <=1 video, edit-in-place first)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from profiles import resolve_heroine

SEG_HEADER_RE = re.compile(
    r"^Seg\s*(\d+)\s+(\d+)[–\-](\d+)s\s*\[([^\]\s]+)\s*([^\]]*)\]",
    re.IGNORECASE,
)
DIALOGUE_LINE_RE = re.compile(
    r'^(Nova|女主|Heroine)\s*[:：]\s*"([^"]+)"\s*\[([^\]]+)\]',
    re.IGNORECASE,
)
ZH_LINE_RE = re.compile(r"^中文\s*[:：]\s*(.+)$")
ACTION_CARD_RE = re.compile(r"^动作卡\s*[:：]\s*(.+)$")
VISUAL_DESC_RE = re.compile(r"^画面\s*[:：]\s*(.+)$")
PRESENCE_RE = re.compile(r"^在场\s*[:：]\s*(.+)$")

DEFAULT_MUST_NOT_SHOW = [
    "no AI-rendered readable text, titles, captions, subtitles, UI overlays, or watermarks (all graphics added in post)",
    "no extra characters, bystanders, or male figures",
    "no outfit, hairstyle, or face changes",
    "no teleported or disappearing props",
    "no burned-in AI生成 label",
    "no giant black panels or empty white boxes",
]

NEGATIVE_CLAUSE_RE = re.compile(
    r"(?:no|not|without|never|avoid|zero|forbid(?:den)?|ban(?:ned)?|禁止|不要|严禁|无)\s+"
    r"[^,.;\n。；，]{0,80}",
    re.IGNORECASE,
)
AI_TEXT_RENDER_RE = re.compile(
    r"\b(?:render\s+text|readable\s+text|show\s+title|title\s+overlay|burn(?:ed)?[\-\s]?in\s+subtitle|"
    r"subtitle\s+text|text\s+on\s+screen|ui\s+overlay|cheat\s+sheet\s+text|floating\s+label|"
    r"watermark|printed\s+words|phone\s+screen\s+text)\b|"
    r"(?:画面中显示文字|生成文字|画面带字幕|烧录字幕|显示标题文字|带水印|屏幕文字)",
    re.IGNORECASE,
)

HIGH_FAILURE_PHYSICS_PATTERNS = [
    (
        re.compile(r"从天上砸落|垂直飞坠|falling\s+from\s+(?:the\s+)?sky|mid[\-\s]?air\s+catch|drops?\s+from\s+above", re.I),
        "Anchor the landed/impact state (skillet resting on grass with a small settling dust puff) in the first frame; avoid simulating complex mid-air falling collisions.",
    ),
    (
        re.compile(r"360[\s°度]*(?:spin|rotate|turn|旋转)|fast\s+spin|急速旋转|快速转身", re.I),
        "Replace 360-degree fast spins with a gentle 15-30 degree turn or slow push-in to preserve face/outfit consistency.",
    ),
    (
        re.compile(r"phone\s+screen|tiny\s+text|手机屏幕文字|阅读小字", re.I),
        "Do not ask the model to render readable screen text; show only clean gesture/silhouette and overlay graphics in post-production.",
    ),
    (
        re.compile(r"juggling|multiple\s+flying\s+objects|碎片四溅|爆炸飞溅", re.I),
        "Simplify multi-object trajectories into a single grounded hero prop with subtle settling motion.",
    ),
]

PROP_KEYWORDS = [
    ("cast iron", "black cast-iron skillet"),
    ("skillet", "black cast-iron skillet"),
    ("iron pan", "black cast-iron skillet"),
    ("铁锅", "black cast-iron skillet"),
    ("dish soap", "dish soap bottle & gentle suds"),
    ("soap", "soap / suds prop"),
    ("洗洁精", "dish soap bottle & gentle suds"),
    ("肥皂", "bar soap comparison prop"),
    ("sponge", "kitchen sponge"),
    ("海绵", "kitchen sponge"),
    ("sink", "kitchen sink with warm running water"),
    ("水槽", "kitchen sink with warm running water"),
    ("towel", "clean kitchen towel"),
    ("paper towel", "paper towel / dry cloth"),
    ("擦干", "clean towel wiping pan dry"),
    ("oil", "thin sheen of cooking oil on pan"),
    ("涂油", "thin sheen of cooking oil on pan"),
    ("seasoning", "dark polymerized seasoning surface (macro/micro)"),
    ("油膜", "dark polymerized seasoning layer"),
    ("rust", "rust contrast detail"),
    ("生锈", "rust contrast detail"),
    ("dishwasher", "dishwasher visual cue (no readable UI)"),
    ("洗碗机", "dishwasher visual cue"),
    ("micro", "microscopic surface cross-section"),
    ("微观", "microscopic surface cross-section"),
    ("backyard", "sunlit American backyard lawn"),
    ("后院", "sunlit American backyard lawn"),
    ("kitchen", "bright home kitchen counter"),
    ("厨房", "bright home kitchen counter"),
    ("brain", "stylized brain / cognitive visual cue"),
    ("chess", "chess / strategy visual prop"),
    ("book", "book prop (blank/abstract cover, no readable text)"),
    ("coffee", "coffee mug prop"),
    ("cat", "chubby domestic cat"),
]


def _normalize_speaker(raw: str) -> str:
    return "Nova" if raw.strip().lower() == "nova" else "Heroine"


def _parse_action_card(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    parts = re.split(r"[；;]", text)
    for part in parts:
        if "=" in part:
            k, v = part.split("=", 1)
            k_clean = k.strip()
            v_clean = v.strip()
            if k_clean == "唯一主动作":
                out["main_action"] = v_clean
            else:
                out[k_clean.lower()] = v_clean
    return out


def _parse_time_meta(meta: str) -> tuple[str, float | None, float | None]:
    parts = [p.strip() for p in meta.split("|")]
    line_id = parts[0] if parts else ""
    start_s: float | None = None
    end_s: float | None = None
    for p in parts[1:]:
        m = re.search(r"(\d+(?:\.\d+)?)\s*[–\-]\s*(\d+(?:\.\d+)?)s", p)
        if m:
            start_s = float(m.group(1))
            end_s = float(m.group(2))
            break
    return line_id, start_s, end_s


def parse_script_segments(script_text: str) -> list[dict[str, Any]]:
    """Parse Seg1..Seg6 blocks, spoken lines, action cards, and visual notes from script-draft.md."""
    segments: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    last_line: dict[str, Any] | None = None

    for raw_line in script_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        m_seg = SEG_HEADER_RE.match(line)
        if m_seg:
            seg_num = int(m_seg.group(1))
            t_start = float(m_seg.group(2))
            t_end = float(m_seg.group(3))
            scale = m_seg.group(4).strip()
            title = m_seg.group(5).strip()
            current = {
                "segment": seg_num,
                "id": f"seg{seg_num}",
                "time_range_s": [t_start, t_end],
                "scale": scale,
                "scene_title": title,
                "spoken_lines": [],
                "action_card": {},
                "visual_desc": "",
                "presence": "",
            }
            segments.append(current)
            last_line = None
            continue

        if current is None:
            continue

        if line.startswith("## "):
            current = None
            last_line = None
            continue

        m_dial = DIALOGUE_LINE_RE.match(line)
        if m_dial:
            speaker = _normalize_speaker(m_dial.group(1))
            en_text = m_dial.group(2).strip()
            line_id, s_t, e_t = _parse_time_meta(m_dial.group(3))
            item = {
                "id": line_id,
                "speaker": speaker,
                "start_s": s_t,
                "end_s": e_t,
                "en": en_text,
                "zh": "",
            }
            current["spoken_lines"].append(item)
            last_line = item
            continue

        m_zh = ZH_LINE_RE.match(line)
        if m_zh and last_line is not None:
            last_line["zh"] = m_zh.group(1).strip()
            continue

        m_ac = ACTION_CARD_RE.match(line)
        if m_ac:
            current["action_card"] = _parse_action_card(m_ac.group(1))
            continue

        m_vis = VISUAL_DESC_RE.match(line)
        if m_vis:
            current["visual_desc"] = m_vis.group(1).strip()
            continue

        m_pres = PRESENCE_RE.match(line)
        if m_pres:
            current["presence"] = m_pres.group(1).strip()
            continue

    return segments


def _extract_must_show(seg: dict[str, Any]) -> list[str]:
    anchors: list[str] = [
        "Nova (LEFT, silver-grey uniform, 1.12x taller) & Earth woman (RIGHT, same ground plane)"
    ]
    ac = seg.get("action_card", {})
    if ac.get("scene"):
        anchors.append(f"setting: {ac['scene']}")
    elif seg.get("scene_title"):
        anchors.append(f"setting: {seg['scene_title']}")
    if ac.get("main_action"):
        anchors.append(f"hero action: {ac['main_action']}")

    vis_raw = seg.get("visual_desc", "")
    neg_spans = " ".join(
        re.findall(r"(?:无|不要|禁止|不走向|硬切到|no\s+)[^，。.;,\n]{1,30}", vis_raw, flags=re.I)
    ).lower()
    vis_positive = re.sub(r"(?:无|不要|禁止|不走向|硬切到|no\s+)[^，。.;,\n]{1,30}", "", vis_raw, flags=re.I)
    corpus = " ".join(
        [
            ac.get("scene", ""),
            ac.get("main_action", ""),
            vis_positive,
            " ".join(l.get("en", "") + " " + l.get("zh", "") for l in seg.get("spoken_lines", [])),
        ]
    ).lower()

    # Map Chinese exclusion cues to corresponding English prop descriptions
    excluded_descs: set[str] = set()
    for kw, desc in PROP_KEYWORDS:
        if kw in neg_spans:
            excluded_descs.add(desc)
    if "洗洁精" in neg_spans or "soap" in neg_spans:
        excluded_descs.update({"dish soap bottle & gentle suds", "soap / suds prop"})

    seen: set[str] = set()
    for kw, desc in PROP_KEYWORDS:
        if kw in corpus and desc not in seen and desc not in excluded_descs:
            seen.add(desc)
            anchors.append(f"prop/detail: {desc}")

    return anchors


def _detect_safe_choreography(seg: dict[str, Any]) -> list[str]:
    blob = " ".join(
        [
            seg.get("action_card", {}).get("main_action", ""),
            seg.get("visual_desc", ""),
            seg.get("scene_title", ""),
        ]
    )
    notes: list[str] = []
    for pattern, advice in HIGH_FAILURE_PHYSICS_PATTERNS:
        if pattern.search(blob) and advice not in notes:
            notes.append(advice)
    return notes


def _build_beat_timeline(seg: dict[str, Any]) -> list[dict[str, Any]]:
    t0, t1 = seg["time_range_s"]
    lines = seg.get("spoken_lines", [])
    ac = seg.get("action_card", {})
    main_action = ac.get("main_action") or seg.get("scene_title") or "steady dialogue interaction"

    beats: list[dict[str, Any]] = []
    if not lines:
        return [
            {
                "beat": 1,
                "start_s": 0.0,
                "end_s": 5.0,
                "speaker": "Heroine",
                "line_ids": [],
                "visual_action": f"Establish scene ({seg.get('scene_title', '')}); {main_action}",
            },
            {
                "beat": 2,
                "start_s": 5.0,
                "end_s": 10.0,
                "speaker": "Nova",
                "line_ids": [],
                "visual_action": "Nova responds calmly with clear explanatory gesture, holding end composition",
            },
        ]

    if len(lines) <= 3:
        grouped = [[ln] for ln in lines]
    else:
        grouped = [[lines[0]], [lines[1]], lines[2:]]

    n = len(grouped)
    default_slots = (
        [(0.0, 3.5), (3.5, 7.0), (7.0, 10.0)]
        if n == 3
        else ([(0.0, 5.0), (5.0, 10.0)] if n == 2 else [(0.0, 10.0)])
    )

    for idx, grp in enumerate(grouped):
        first_ln = grp[0]
        last_ln = grp[-1]
        rel_start = (
            round(max(0.0, first_ln["start_s"] - t0), 2)
            if first_ln.get("start_s") is not None
            else default_slots[idx][0]
        )
        rel_end = (
            round(min(10.0, last_ln["end_s"] - t0), 2)
            if last_ln.get("end_s") is not None
            else default_slots[idx][1]
        )
        if rel_end <= rel_start:
            rel_start, rel_end = default_slots[idx]

        speaker = first_ln["speaker"]
        other = "Nova" if speaker == "Heroine" else "Heroine"
        en_summary = " / ".join(ln["en"] for ln in grp)
        if idx == 0:
            action_text = f"{speaker} speaks ({en_summary}); {main_action}; {other} listens attentively"
        elif idx == n - 1:
            action_text = f"{speaker} delivers closing beat ({en_summary}); calm gesture toward hero prop; settle cleanly for handoff"
        else:
            action_text = f"{speaker} responds ({en_summary}); clear focused gesture tied to copy; {other} reacts naturally"

        beats.append(
            {
                "beat": idx + 1,
                "start_s": rel_start,
                "end_s": rel_end,
                "speaker": speaker,
                "line_ids": [ln["id"] for ln in grp if ln.get("id")],
                "visual_action": action_text,
            }
        )
    return beats


def _scene_location_tag(seg: dict[str, Any]) -> str:
    text = (seg.get("action_card", {}).get("scene", "") + " " + seg.get("scene_title", "")).lower()
    for tag, kws in [
        ("backyard", ["后院", "草地", "庭院", "backyard", "lawn", "yard"]),
        ("micro", ["微观", "micro", "剖面", "放大"]),
        ("kitchen", ["厨房", "水槽", "台面", "kitchen", "sink", "counter"]),
    ]:
        if any(k in text for k in kws):
            return tag
    return seg.get("scale", "unknown").lower()


def build_shot_spec(
    script_path: Path,
    manifest_path: Path | None = None,
    heroine: str = "v4",
    voice_profile: str | None = None,
) -> dict[str, Any]:
    """Build a complete shot-spec.json dictionary from script-draft.md + optional voice manifest."""
    script_text = script_path.read_text(encoding="utf-8")
    raw_segments = parse_script_segments(script_text)
    if not raw_segments:
        raise ValueError(f"No Seg1..Seg6 blocks found in {script_path}")

    manifest_lines: dict[str, dict[str, Any]] = {}
    episode_id = script_path.parent.name
    if manifest_path and manifest_path.is_file():
        mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
        episode_id = mdata.get("episode", episode_id)
        for ln in mdata.get("lines", []):
            if ln.get("id"):
                manifest_lines[ln["id"]] = ln

    h_profile = resolve_heroine(heroine)
    base_refs = [
        "characters/alien-three-view.jpg",
        f"characters/{h_profile['ref_image']}",
        h_profile.get("height_ref", "characters/nova-heroine-height-scale-1.12.jpg"),
    ]

    built_segments: list[dict[str, Any]] = []
    loc_tags = [_scene_location_tag(s) for s in raw_segments]

    for i, seg in enumerate(raw_segments):
        for ln in seg["spoken_lines"]:
            ml = manifest_lines.get(ln["id"])
            if ml:
                ln["start_s"] = ml.get("start_s", ln["start_s"])
                ln["end_s"] = ml.get("end_s", ln["end_s"])
                if ml.get("zh") and not ln["zh"]:
                    ln["zh"] = ml["zh"]

        prev_same_scene = i > 0 and loc_tags[i] == loc_tags[i - 1]
        next_same_scene = i + 1 < len(raw_segments) and loc_tags[i] == loc_tags[i + 1]
        ac = seg.get("action_card", {})
        scale = ac.get("scale") or seg["scale"]
        camera = ac.get("camera") or ("static" if seg["segment"] in (1, 6) else "slow push-in")
        scene_desc = ac.get("scene") or seg["scene_title"]

        ref_stack = list(base_refs)
        if prev_same_scene:
            ref_stack.append(f"continuity/seg{seg['segment'] - 1}-last-frame.jpg")

        framing: dict[str, Any] = {
            "aspect_ratio": "9:16",
            "no_head_cropping": True,
            "nova_height_ratio": 1.12,
        }
        if seg["segment"] == 1:
            framing["cover_headroom_min_pct"] = 22
            framing["douyin_safe_crop_check"] = True

        from_prev = (
            "Opening establishing frame; full-body two-shot on same ground plane with clean >=22% top headroom."
            if i == 0
            else (
                f"Continue directly from seg{seg['segment'] - 1} end state in same {loc_tags[i]} setting; keep lighting, outfit, and LEFT/RIGHT blocking locked."
                if prev_same_scene
                else f"Intentional hard cut from {loc_tags[i - 1]} to {loc_tags[i]}; preserve identical Nova/Heroine faces, outfits, 1.12x height ratio, and LEFT/RIGHT blocking."
            )
        )
        to_next = (
            "Hold clean two-shot ending pose for final 0.5s with no awkward mid-blink or clipped hands."
            if i + 1 == len(raw_segments)
            else (
                f"Settle cleanly in {loc_tags[i]} so last frame serves as direct visual anchor for seg{seg['segment'] + 1}."
                if next_same_scene
                else f"Hold crisp end state for clean hard cut to seg{seg['segment'] + 1} ({loc_tags[i + 1]})."
            )
        )

        built_segments.append(
            {
                "segment": seg["segment"],
                "id": seg["id"],
                "time_range_s": seg["time_range_s"],
                "scale": scale,
                "scene_title": seg["scene_title"],
                "scene": scene_desc,
                "camera": camera,
                "main_action": ac.get("main_action", ""),
                "spoken_lines": seg["spoken_lines"],
                "beat_timeline": _build_beat_timeline(seg),
                "blocking": {
                    "nova_side": "LEFT",
                    "heroine_side": "RIGHT",
                    "same_ground_plane": True,
                    "nova_height_ratio": 1.12,
                    "cut_change": False,
                },
                "must_show": _extract_must_show(seg),
                "must_not_show": list(DEFAULT_MUST_NOT_SHOW),
                "continuity": {
                    "location_tag": loc_tags[i],
                    "from_prev_end_state": from_prev,
                    "to_next_start_state": to_next,
                    "anchor_prev_last_frame": prev_same_scene,
                },
                "framing_rules": framing,
                "reference_stack": ref_stack,
                "safe_choreography_notes": _detect_safe_choreography(seg),
                "gacha_budget": {
                    "max_firstframe_attempts": 2,
                    "max_video_attempts": 1,
                    "prefer_in_place_edit": True,
                    "firstframe_attempts": 0,
                    "video_attempts": 0,
                    "retry_log": [],
                },
            }
        )

    return {
        "schema_version": 1,
        "episode": episode_id,
        "source_script": str(script_path),
        "source_manifest": str(manifest_path) if manifest_path else None,
        "heroine_profile": heroine,
        "voice_profile": voice_profile,
        "anti_gacha_rules": {
            "max_reference_images": 4,
            "max_beats_per_10s": 3,
            "max_firstframe_attempts": 2,
            "max_video_attempts": 1,
            "prefer_in_place_edit": True,
            "text_free_generation": True,
        },
        "segments": built_segments,
    }


def _has_positive_ai_text_request(text: str) -> bool:
    if not text:
        return False
    stripped = NEGATIVE_CLAUSE_RE.sub("", text)
    return bool(AI_TEXT_RENDER_RE.search(stripped))


def validate_shot_spec(spec: dict[str, Any]) -> list[str]:
    """Validate a shot-spec.json dictionary. Returns a list of error strings (empty = PASS)."""
    errors: list[str] = []
    segments = spec.get("segments")
    if not isinstance(segments, list) or not segments:
        return ["missing or empty segments list"]

    if len(segments) != 6:
        errors.append(f"expected 6 segments (seg1-seg6), found {len(segments)}")

    prev_blocking: dict[str, Any] | None = None
    for idx, seg in enumerate(segments):
        sid = seg.get("id") or f"seg{idx + 1}"

        must_show = seg.get("must_show")
        if not isinstance(must_show, list) or not [x for x in must_show if isinstance(x, str) and x.strip()]:
            errors.append(f"{sid}: missing must_show visual anchors")

        beats = seg.get("beat_timeline")
        if not isinstance(beats, list) or len(beats) == 0:
            errors.append(f"{sid}: missing beat_timeline")
        elif len(beats) > 3:
            errors.append(f"{sid}: beat_timeline has {len(beats)} beats (>3 causes video-model chaos & rerolls)")

        prompt_fields = [
            ("firstframe_prompt", seg.get("firstframe_prompt", "")),
            ("video_prompt", seg.get("video_prompt", "")),
        ]
        if isinstance(beats, list):
            for b in beats:
                prompt_fields.append((f"beat {b.get('beat')}", b.get("visual_action", "")))
        for fname, fval in prompt_fields:
            if isinstance(fval, str) and _has_positive_ai_text_request(fval):
                errors.append(f"{sid}: {fname} asks model to render readable text/UI/subtitles (violates text-free frame rule)")

        cont = seg.get("continuity") or {}
        if not str(cont.get("from_prev_end_state", "")).strip():
            errors.append(f"{sid}: missing continuity.from_prev_end_state")
        if not str(cont.get("to_next_start_state", "")).strip():
            errors.append(f"{sid}: missing continuity.to_next_start_state")

        blocking = seg.get("blocking") or {}
        if prev_blocking is not None:
            swapped = (
                blocking.get("nova_side") != prev_blocking.get("nova_side")
                or blocking.get("heroine_side") != prev_blocking.get("heroine_side")
            )
            if swapped and not blocking.get("cut_change"):
                errors.append(f"{sid}: swapped Nova/Heroine LEFT/RIGHT blocking without declared cut_change=true")
        prev_blocking = blocking

        physics_blob = " ".join(
            [
                str(seg.get("firstframe_prompt", "")),
                str(seg.get("video_prompt", "")),
                str(seg.get("main_action", "")),
                " ".join(str(b.get("visual_action", "")) for b in (beats or []) if isinstance(b, dict)),
            ]
        )
        triggered = [p for p, _ in HIGH_FAILURE_PHYSICS_PATTERNS if p.search(physics_blob)]
        safe_notes = seg.get("safe_choreography_notes") or []
        if triggered and not [n for n in safe_notes if isinstance(n, str) and n.strip()]:
            errors.append(f"{sid}: high-failure physics detected without safe_choreography_notes rewrite")

        refs = seg.get("reference_stack") or []
        if len(refs) > 4:
            errors.append(f"{sid}: reference_stack has {len(refs)} refs (>4 causes ref overload & character drift)")

        framing = seg.get("framing_rules") or {}
        if seg.get("segment") == 1 or sid == "seg1":
            if (framing.get("cover_headroom_min_pct") or 0) < 22:
                errors.append(f"{sid}: cover_headroom_min_pct must be >= 22 for cover & Douyin crop safety")

        gb = seg.get("gacha_budget") or {}
        max_ff = gb.get("max_firstframe_attempts", 2)
        max_vid = gb.get("max_video_attempts", 1)
        ff_used = gb.get("firstframe_attempts", 0)
        vid_used = gb.get("video_attempts", 0)
        retry_log = gb.get("retry_log") or []
        if ff_used > max_ff:
            errors.append(f"{sid}: firstframe_attempts ({ff_used}) exceeds gacha budget ({max_ff}); simplify shot or edit in place")
        if vid_used > max_vid:
            errors.append(f"{sid}: video_attempts ({vid_used}) exceeds gacha budget ({max_vid}); fix first frame instead of re-rolling video")
        if (ff_used > 1 or vid_used > 1) and not retry_log:
            errors.append(f"{sid}: retry occurred without retry_log reason")

    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", type=Path, help="path to script-draft.md")
    ap.add_argument("--manifest", type=Path, help="optional path to voice/manifest.json")
    ap.add_argument("--out", type=Path, help="output path for shot-spec.json")
    ap.add_argument("--heroine", default="v4", help="heroine profile id")
    ap.add_argument("--voice-profile", default=None, help="optional voice profile id")
    ap.add_argument("--validate", type=Path, help="validate an existing shot-spec.json")
    args = ap.parse_args()

    if args.validate:
        spec = json.loads(args.validate.read_text(encoding="utf-8"))
        issues = validate_shot_spec(spec)
        if issues:
            for item in issues:
                print("FAIL", item)
            return 1
        print(f"PASS shot-spec validated ({len(spec.get('segments', []))} segments): {args.validate}")
        return 0

    if not args.script or not args.out:
        ap.error("provide either --validate <shot-spec.json> or both --script and --out")

    spec = build_shot_spec(
        args.script,
        manifest_path=args.manifest,
        heroine=args.heroine,
        voice_profile=args.voice_profile,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    issues = validate_shot_spec(spec)
    if issues:
        for item in issues:
            print("WARN", item)
        return 1
    print(f"WROTE {args.out} ({len(spec['segments'])} segments, PASS)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
