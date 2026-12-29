import json
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from alien_check import check_nova
from gate_check import check, evaluate, STATES, TEMPLATE
from prompt_assemble import assemble
from timeline import measure


def project():
    return json.loads(TEMPLATE.read_text())


def test_notes_are_not_dialogue():
    errors, _ = check_nova("为什么？1.12 微观 截图\n女主: Hello there.")
    assert any("question" in e for e in errors)
    assert any("bookmark" in e for e in errors)


def test_geese():
    path = ROOT.parents[1] / "nova-tiktok/ep-goose-cancer"
    errors, _ = check_nova('女主: "Nova, they say geese are the only land animal that never gets cancer. True?"')
    assert any("4.52s" in e for e in errors)
    assert check_nova((path / "script-v4.md").read_text()) == ([], [])


def test_profile():
    prompt = assemble("A woman walks", "turn", "Macro", "pan", "Why?", "next")
    assert "yellow bow" in prompt and "beige" not in prompt
    with pytest.raises(ValueError):
        assemble("man", "turn", "Macro", "pan", "Why?")


def test_scoped_waiver():
    p = project()
    p["qc"]["height_measurements"] = [{"frame":"a", "ratio":None, "note":"cropped"},
                                       {"frame":"b", "ratio":1.18}]
    assert check(p)
    p["qc"]["height_waivers"]["b"] = {"ratio":1.18, "approval":"recorded decision"}
    assert not check(p)
    p["qc"]["height_measurements"][1]["ratio"] = 1.19
    assert check(p)


def test_blocked(tmp_path):
    p = project()
    p.update(state="blocked", blocked_from="topic", blocked_reason="no quota")
    assert evaluate(p, tmp_path, True)[1]


def wav(path, seconds):
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", ""))
        f.writeframes(b"\0\0" * int(8000 * seconds))


def test_whole_local_flow_and_stale_files(tmp_path):
    p = project()
    p.update(episode="sample", title="Question?")
    for stage, fields in p["reviews"].items():
        p["evidence"][stage] = "sample record"
        for key in fields:
            fields[key] = "test observation"
    for role in p["artifacts"]:
        p["artifacts"][role] = role
        (tmp_path / role).write_text("test file")
    script = tmp_path / p["script_file"]
    script.write_text('Macro 微观 1.12\n女主: "Can birds fly?"\nNova: "No. Save this. Comment your team."')
    (tmp_path / "lines").mkdir()
    lines = []
    for n, (speaker, text) in enumerate([("Heroine","Can birds fly?"),("Nova","No. Save this. Comment your team.")], 1):
        wav(tmp_path / "lines" / str(n), n)
        lines.append(dict(id=n, speaker=speaker, text=text, wav=str(n)))
    (tmp_path / "manifest.json").write_text(json.dumps(dict(lines=lines, pause_between_lines_s=.3)))
    mix = tmp_path / "mix"
    wav(mix, 3)
    with pytest.raises(ValueError, match="differs"):
        measure(script, tmp_path, mix)
    wav(mix, 3.3)
    (tmp_path / "timeline").write_text(json.dumps(measure(script, tmp_path, mix)))
    (tmp_path / "metrics").write_text("集名,平台,观察窗口,主指标,数据出处,下次只改一项\n" +
        "".join(f"sample,{platform},24h,分享率,测试,首句\n" for platform in p["platforms"]))
    for stage in STATES[:-1]:
        assert p["state"] == stage
        if stage in ("script", "firstframe", "assembly"):
            assert evaluate(p, tmp_path, True)[1]
            p["confirmations"]["publish" if stage == "assembly" else stage] = True
        if stage == "script":
            assert any("warning_review" in e for e in evaluate(p, tmp_path, True)[1])
            p["reviews"]["script"]["warning_review"] = "synthetic short fixture without numbers"
        if stage == "voice":
            p["qc"].update(nova_f0_hz=189, speech_rate_wps=[3,3])
        if stage == "firstframe":
            p["qc"]["height_measurements"] = [1.12]
        if stage == "assembly":
            assert evaluate(p, tmp_path, True)[1]
            p["qc"].update(black_block=False, subtitle_overflow=False, watermark=False)
        if stage == "publish":
            assert evaluate(p, tmp_path, True)[1]
            for receipt in p["publish"].values():
                receipt.update(status="live", url="https://example.org/test", ai_declared=True, comment_status="pending")
        p, errors = evaluate(p, tmp_path, True)
        assert not errors, errors
    assert p["state"] == "done"
    (tmp_path / "master").write_text("another cut")
    assert any("assembly changed" in e for e in evaluate(p, tmp_path)[1])


def test_preview_local_assets_and_times(tmp_path):
    from rough_cut import build
    mix, timeline, shots = (tmp_path / s for s in ("voice.wav","timeline.json","shots.csv"))
    wav(mix, 1)
    timeline.write_text(json.dumps(dict(duration_s=1, lines=[dict(text="</script>")])))
    (tmp_path / "a.jpg").write_bytes(b"preview")
    shots.write_text("start_s,frame,overlay\n0,a.jpg,\n")
    page = build(timeline, mix, shots)
    assert "data:audio/wav" in page and "data:image/jpeg" in page
    assert page.count("</script>") == 1 and "__BOARD__" not in page
    shots.write_text("start_s,frame,overlay\n1,a.jpg,\n")
    with pytest.raises(ValueError):
        build(timeline, mix, shots)
