"""Check completed stages. --next previews one transition; --advance saves it locally."""
import argparse
import copy
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import wave

from alien_check import check_nova
from profiles import known_genre_ids, known_heroine_ids, known_voice_ids, resolve_voice
from shot_plan import PROP_KEYWORDS, validate_shot_spec
from timeline import measure

STATES = "topic script voice firstframe video assembly publish review done".split()
TEMPLATE = Path(__file__).resolve().parents[1] / "templates/project.json"
LOCKS = json.loads(TEMPLATE.read_text())["locks"]
QUESTIONS = {
    "topic": "audience_evidence before_after angles choice primary_metric experiment",
    "script": "blind_review payoff science_limits misreading first_ten_seconds bookmark ending",
    "voice": "listening visual_change silent_test rough_cut recall",
    "firstframe": "identity composition motion_space cover",
    "video": "critical_action continuity exceptions",
    "assembly": "phone silent audio_only sync title_claims upload_check",
    "publish": "duplicate_check readback comments",
    "review": "baseline retention audience_quotes uncertainty next_change",
}
FILES = {
    "topic": [], "script": ["script_file"], "voice": ["mix", "timeline", "storyboard", "rough_cut"],
    "firstframe": ["frames"], "video": ["shot_qc"], "assembly": ["master"],
    "publish": [], "review": ["metrics"],
}
CONFIRM = {"script": "script", "firstframe": "firstframe", "assembly": "publish"}


def filled(value):
    return isinstance(value, str) and value.strip().lower() not in ("", "-", "todo", "pass", "待填", "待定")


def between(x, lo, hi):
    return type(x) in (float, int) and lo <= x <= hi


def check_shot_alignment(shot_spec_path: Path, script_path: Path | None = None) -> list[str]:
    """Validate shot-spec.json before firstframe/video generation to block drift & gacha waste."""
    if not shot_spec_path.is_file() or not shot_spec_path.stat().st_size:
        return [f"missing or empty shot_spec: {shot_spec_path}"]
    try:
        spec = json.loads(shot_spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid shot_spec JSON: {exc}"]

    errors = validate_shot_spec(spec)
    if script_path is not None and script_path.is_file():
        script_lower = script_path.read_text(encoding="utf-8").lower()
        seg_corpus = " ".join(
            " ".join(s.get("must_show", []))
            + " "
            + " ".join(ln.get("en", "") + " " + ln.get("zh", "") for ln in s.get("spoken_lines", []))
            for s in spec.get("segments", [])
        ).lower()
        # Check key props mentioned in the script are reflected in shot-spec visual anchors
        checked_descs: set[str] = set()
        for kw, desc in PROP_KEYWORDS:
            if kw in script_lower and desc not in checked_descs:
                checked_descs.add(desc)
                if kw not in seg_corpus and desc.lower() not in seg_corpus:
                    errors.append(f"shot-alignment: script prop '{kw}' ({desc}) missing from shot-spec must_show/spoken_lines")
    return errors


def _expected_locks(p):
    expected = dict(LOCKS)
    vp = p.get("voice_profile")
    if vp and vp in known_voice_ids():
        v = resolve_voice(vp)
        expected["heroine_voice"] = v["heroine_voice"]
        if v.get("nova_native"):
            expected["nova_voice"] = v["nova_voice"]
    return expected


def qc_errors(p, idx):
    errors = []
    qc = p["qc"]
    heights = qc.get("height_measurements", [])
    if idx >= STATES.index("video") and not heights:
        errors.append("missing height measurements")
    for i, item in enumerate(heights):
        row = item if isinstance(item, dict) else {"ratio": item}
        frame = row.get("frame", str(i))
        ratio = row.get("ratio")
        if ratio is None and filled(row.get("note")):
            continue
        if not between(ratio, 1.10, 1.14):
            if p.get("workflow_version") != 4:
                legacy = p.get("evidence", {}).get("height_waiver", "")
                if f"{frame}={ratio}" in legacy and "accepted" in legacy:
                    continue
            waiver = qc.get("height_waivers", {}).get(frame, {})
            if not (between(ratio, .01, 10) and waiver.get("ratio") == ratio and filled(waiver.get("approval"))):
                errors.append(f"height {frame}={ratio} outside 1.10–1.14 or missing; check specific approval")

    vp = p.get("voice_profile")
    f0_range = (180, 198)
    if vp and vp in known_voice_ids():
        v = resolve_voice(vp)
        f0_range = tuple(v["nova_f0_range"]) if v.get("nova_f0_range") else None

    hz = qc.get("nova_f0_hz")
    rates = qc.get("speech_rate_wps", [])
    if f0_range is not None:
        if (idx >= 3 or hz is not None) and not between(hz, f0_range[0], f0_range[1]):
            errors.append("missing or invalid Nova F0")
    elif hz is not None and not between(hz, 120, 350):
        errors.append("invalid native Nova F0")

    if idx >= 3 and not rates:
        errors.append("missing measured speech rates")
    for i, rate in enumerate(rates, 1):
        if not between(rate, 2.6, 3.1):
            errors.append(f"L{i:02} speech rate {rate} outside 2.6–3.1")
    for key in ("black_block", "watermark", "subtitle_overflow"):
        if qc.get(key) is True or (idx >= 6 and qc.get(key) is not False):
            errors.append(f"{key} present or unchecked")
    return errors


def check(p):
    errors = []
    state = p.get("state")
    if state == "blocked":
        if not filled(p.get("blocked_reason")):
            errors.append("blocked without reason")
        state = p.get("blocked_from")
    if state not in STATES:
        return ["invalid state or blocked_from"]
    idx = STATES.index(state)
    vp = p.get("voice_profile")
    if vp is not None and vp not in known_voice_ids():
        errors.append("unknown voice profile")
    genre = p.get("genre")
    if genre is not None and genre not in known_genre_ids():
        errors.append("unknown genre")
    for key, expected in _expected_locks(p).items():
        actual = p["locks"].get(key)
        if key == "heroine_voice" and p.get("workflow_version") != 4:
            actual = str(actual).removeprefix("edge-tts ").split(" (")[0]
        if actual != expected:
            errors.append(f"lock {key} differs from template")
    if idx and p.get("workflow_version") == 4:
        for key in ("episode", "title"):
            if not filled(p.get(key)):
                errors.append(f"missing {key}")
    if p.get("heroine_profile", "v4") not in known_heroine_ids():
        errors.append("unknown heroine profile")
    errors.extend(qc_errors(p, idx))
    for stage in STATES[:idx]:
        if stage in CONFIRM and p["confirmations"].get(CONFIRM[stage]) is not True:
            errors.append(f"{CONFIRM[stage]} not confirmed")
        evidence = p.get("evidence", {})
        legacy_frames = stage == "firstframe" and p.get("workflow_version") != 4 and evidence.get("firstframes")
        if not legacy_frames and not filled(evidence.get(stage)):
            errors.append(f"missing evidence.{stage}")
        if p.get("workflow_version") == 4:
            fields = p["reviews"].get(stage, {})
            missing = [k for k in QUESTIONS[stage].split() if not filled(fields.get(k))]
            if missing:
                errors.append(f"reviews.{stage} missing " + ", ".join(missing))
    if p.get("workflow_version") == 4:
        if not p["platforms"] or not set(p["platforms"]) <= {"tiktok", "douyin"}:
            errors.append("invalid platforms")
        for platform in p["platforms"]:
            receipt = p["publish"].get(platform, {})
            if idx >= 7:
                status = receipt.get("status")
                if status not in ("pending", "live") or not filled(receipt.get("url" if status == "live" else "record")):
                    errors.append(f"{platform}: missing URL or pending receipt")
                if receipt.get("ai_declared") is not True or not filled(receipt.get("comment_status")):
                    errors.append(f"{platform}: check AI declaration and comments")
                if idx == 8 and status != "live":
                    errors.append(f"{platform}: still pending")
    elif idx >= 7 and not p["publish"].get("url"):
        errors.append("missing publish URL")
    return errors


def fingerprint(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def files_for(p, stage, root):
    roles = FILES[stage].copy()
    if stage == "assembly":
        for platform in p["platforms"]:
            roles.extend(platform + "_" + role for role in ("upload", "cover", "copy"))
    files = {}
    for key in roles:
        name = p["script_file"] if key == "script_file" else p["artifacts"].get(key)
        if not filled(name):
            raise ValueError(f"missing artifact {key}")
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"invalid artifact {key}: {name}")
        if key.endswith("_upload") and path.stat().st_size > 14 * 1024**2:
            raise ValueError(f"{key} >14 MiB")
        files[key] = path
    return files


def validate_files(p, root, completing=None):
    errors = []
    for stage in STATES[:STATES.index(p["state"])]:
        files = files_for(p, stage, root)
        digests = {k: fingerprint(v) for k, v in files.items()}
        if stage == "script":
            digests["heroine_profile"] = p["heroine_profile"]
            if p.get("voice_profile"):
                digests["voice_profile"] = p["voice_profile"]
            if p.get("genre"):
                digests["genre"] = p["genre"]
            issues, warnings = check_nova(files["script_file"].read_text(), genre=p.get("genre", "science"))
            if warnings and not filled(p["reviews"]["script"].get("warning_review")):
                errors.append("record warning_review: " + " / ".join(warnings))
            errors.extend(issues)
        if stage in ("firstframe", "video"):
            shot_spec_rel = p.get("artifacts", {}).get("shot_spec")
            if filled(shot_spec_rel):
                sp = (root / shot_spec_rel).resolve()
                script_p = (root / p["script_file"]).resolve() if filled(p.get("script_file")) else None
                errors.extend(check_shot_alignment(sp, script_p))
        if stage == "review":
            with files["metrics"].open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            for platform in p["platforms"]:
                if not any(row.get("集名") == p["episode"] and row.get("平台") == platform
                           and row.get("观察窗口") == "24h" and filled(row.get("数据出处"))
                           and filled(row.get("主指标")) and filled(row.get("下次只改一项"))
                           for row in rows):
                    errors.append(f"{platform}: missing 24h review or provenance")
        if stage == "voice":
            data = measure(root / p["script_file"], files["mix"].parent, files["mix"])
            if data != json.loads(files["timeline"].read_text()):
                errors.append("timeline stale; rebuild from final voice")
            rates = [line["wps"] for line in data["lines"]]
            if rates != p["qc"]["speech_rate_wps"]:
                errors.append("qc.speech_rate_wps differs from measured timeline")
            if data["lines"][0]["end_s"] > 3:
                errors.append("measured opening exceeds 3s")
        if completing == stage:
            p["snapshots"][stage] = digests
        elif p["snapshots"].get(stage) != digests:
            errors.append(f"{stage} changed or missing snapshot; re-review")
    return errors


def evaluate(p, root, advance=False):
    candidate = copy.deepcopy(p)
    state = p["state"]
    if state == "blocked":
        return p, ["blocked: " + str(p.get("blocked_reason"))] + check(p)
    if advance:
        if p.get("workflow_version") != 4 or state not in QUESTIONS:
            return p, ["transition requires an active v4 stage"]
        candidate["state"] = STATES[STATES.index(state) + 1]
    errors = check(candidate)
    if not errors and candidate.get("workflow_version") == 4:
        errors.extend(validate_files(candidate, root, state if advance else None))
    return candidate, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--next", action="store_true")
    mode.add_argument("--advance", action="store_true")
    parser.add_argument("--shot-spec", type=Path, help="standalone shot-alignment gate check")
    parser.add_argument("--script", type=Path, help="optional script-draft.md for --shot-spec prop coverage check")
    args = parser.parse_args()
    try:
        if args.shot_spec:
            issues = check_shot_alignment(args.shot_spec, args.script)
            if issues:
                for issue in issues:
                    print("STOP", issue)
                raise SystemExit(1)
            print("PASS shot-alignment", args.shot_spec)
            raise SystemExit(0)
        if not args.file:
            parser.error("provide project.json or --shot-spec <shot-spec.json>")
        original = args.file.read_text()
        project = json.loads(original)
        result, errors = evaluate(project, args.file.parent, args.next or args.advance)
        if project.get("evidence", {}).get("height_waiver"):
            print("EXCEPTION", project["evidence"]["height_waiver"])
        if errors:
            for issue in errors:
                print("STOP", issue)
            raise SystemExit(1)
        if args.advance:
            with tempfile.NamedTemporaryFile("w", dir=args.file.parent, delete=False) as tmp:
                json.dump(result, tmp, ensure_ascii=False, indent=2)
                tmp.write("\n")
            if args.file.read_text() != original:
                raise ValueError("project changed during review")
            Path(tmp.name).replace(args.file)
        print("READY" if args.next else "CHECKED", result["state"], "(local records only)")
    except (wave.Error, OSError, TypeError, KeyError, AttributeError, ValueError, IndexError) as exc:
        parser.error(str(exc))
