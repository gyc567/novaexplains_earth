#!/usr/bin/env python3
"""Alien-commerce script checker: pacing, product reveal, micro scenes, compliance."""
import argparse
import re
import sys

SEG_RE = re.compile(r"【(\d+):(\d+)-(\d+):(\d+)\s*([^】]*)】")
BANNED = ["根治", "治愈", "疗效", "保证有效", "全网最低", "销量第一", "最好用", "100%有效", "包治"]
WARN_WORDS = ["最好", "第一", "100%", "最强", "神器", "秒杀", "立刻见效"]


def parse(text):
    matches = list(SEG_RE.finditer(text))
    segs = []
    for i, m in enumerate(matches):
        start = int(m.group(1)) * 60 + int(m.group(2))
        end = int(m.group(3)) * 60 + int(m.group(4))
        body = text[m.end(): matches[i + 1].start() if i + 1 < len(matches) else len(text)]
        dialogue = ""
        dm = re.search(r"【台词】(.*?)(?=【|$)", body, re.S)
        if dm:
            dialogue = re.sub(r"(外星人|地球人)[：:]", "", dm.group(1))
            dialogue = re.sub(r"[\s，。！？、；：\"\"''…—·,.!?;:]", "", dialogue)
        segs.append({"start": start, "end": end, "name": m.group(5).strip(),
                     "body": body, "dialogue_chars": len(dialogue)})
    return segs


def check(text, product=None):
    errors, warnings = [], []
    segs = parse(text)
    if len(segs) < 4:
        errors.append("segments too few: %d (need >=4)" % len(segs))
        return errors, warnings, segs
    total = segs[-1]["end"]
    if not (25 <= total <= 240):
        warnings.append("total %ss outside 25-240s" % total)
    for a, b in zip(segs, segs[1:]):
        if b["start"] > a["end"] + 1:
            warnings.append("time gap: %s ends %ss, %s starts %ss" % (a["name"], a["end"], b["name"], b["start"]))
        if b["start"] < a["end"] - 1:
            errors.append("time overlap: %s / %s" % (a["name"], b["name"]))
    first = segs[0]
    if first["end"] - first["start"] > 8:
        warnings.append("opening segment %ss too long, hook within 5-8s" % (first["end"] - first["start"]))
    if not re.search(r"错|停|别|全是|凭什么", first["body"]):
        warnings.append("opening lacks conflict words")
    for s in segs:
        dur = max(s["end"] - s["start"], 1)
        rate = s["dialogue_chars"] / dur
        if rate > 5.5:
            errors.append("%s dialogue %d chars/%ds = %.1f/s too fast" % (s["name"], s["dialogue_chars"], dur, rate))
        elif rate > 5.0:
            warnings.append("%s dialogue %.1f/s slightly fast" % (s["name"], rate))
        elif s["dialogue_chars"] == 0:
            warnings.append("%s has no dialogue" % s["name"])
    micro = [s for s in segs if re.search(r"微观|缩小进入|内部世界", s["body"])]
    if len(micro) < 2:
        errors.append("micro scenes only %d (need >=2)" % len(micro))
    if product:
        hits = [s for s in segs if product in s["body"] or product in s["name"]]
        if not hits:
            errors.append("product keyword not found: %s" % product)
        else:
            pos = hits[0]["start"] / total if total else 0
            if pos < 0.35:
                errors.append("product reveal at %ss (%.0f%%) too early" % (hits[0]["start"], pos * 100))
            elif pos > 0.70:
                errors.append("product reveal at %ss (%.0f%%) too late" % (hits[0]["start"], pos * 100))
            elif not (0.40 <= pos <= 0.67):
                warnings.append("product reveal at %.0f%%, suggest 45-60%%" % (pos * 100))
    for w in BANNED:
        if w in text:
            errors.append("banned claim word: %s" % w)
    for w in WARN_WORDS:
        if w in text:
            warnings.append("absolute claim word, verify basis: %s" % w)
    # 2026-12-23 user rule: no burned-in AI label; platform declaration only.
    if not re.search(r"勾选[^\n]{0,20}内容由\s*AI\s*生成|平台[^\n]{0,20}AI[^\n]{0,10}声明", text):
        errors.append("missing platform AI declaration checkbox (burned-in label is banned)")
    for line in text.splitlines():
        if re.search(r"禁止|不得|不要|无烧录|不烧录|禁烧录", line):
            continue
        if re.search(r"AI\s*生成标注全程|AI\s*标注全程|画面加\s*AI\s*标识|左上角[^\n]{0,12}AI生成|AILabel", line):
            errors.append("burned-in AI label banned (2026-12-23): " + line.strip()[:80])
            break
    if "实拍" not in text:
        warnings.append("no real-shot demo segment")
    return errors, warnings, segs



def dialogue(text):
    return re.findall(r"""(?im)^[ \t]*(女主|地球人|Heroine|Girl|Nova)\s*[:：][ \t]*["“]?([^\n"”]+)""", text)


def spoken_words(line):
    return len(re.findall(r"[a-zA-Z]+(?:['’][a-zA-Z]+)*|\d+", line))


def check_nova(text, genre="science", strict_v4=False, opening_sfx_sec=0.0, total_sec=60.0):
    """Nova episode script checks (v4): hook/scale/height lock + genre & strict pre-flight checks."""
    errors, warnings = [], []
    lines = dialogue(text)
    first = lines[0][1] if lines else ""
    if not re.search(r"\?|？", first):
        errors.append("nova hook: no rhetorical question in first spoken line")
    words = spoken_words(first)
    max_first_s = max(0.5, 3.0 - float(opening_sfx_sec))
    if words > max_first_s * 3.1:
        errors.append(f"opening: {words} words need at least {words / 3.1:.2f}s > {max_first_s:.2f}s" if opening_sfx_sec else f"opening: {words} words need at least {words / 3.1:.2f}s > 3s")
    opening = re.split(r"(?im)^\s*Seg\s*2\b", text, 1)[0]
    answer = " ".join(line for who, line in dialogue(opening)[1:] if who.lower() == "nova")
    if genre != "satire":
        if not re.search(r"\b(no|not|never|wrong|false|actually|but)\b|n['’]t\b|不是|假的|搞错", answer, re.I):
            warnings.append("review how Nova corrects the misconception")
        if not re.search(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million)\b", answer, re.I):
            warnings.append("review spoken numerical evidence in Seg1")
    else:
        if not re.search(r"虚构|娱乐|fictional|entertainment only", text, re.I):
            errors.append("satire disclaimer: missing fictional entertainment disclaimer")
    if not any(re.search(r"截图|收藏|screenshot|save this", line, re.I) for _, line in lines):
        errors.append("nova bookmark: missing spoken save cue")
    if not any(re.search(r"comment your team|评论区", line, re.I) for _, line in lines):
        warnings.append("review spoken closing invitation")
    if genre != "satire" and "微观" not in text:
        errors.append("nova scale: no micro-world segment")
    if genre != "satire" and not re.search(r"宏观|Macro|拉回|pulls back|推镜|pushes in|缩小", text):
        warnings.append("nova scale: no macro<->micro zoom chain markers (Macro/Transition/Micro/Return)")
    for line in text.splitlines():
        if re.search(r"黑块|空白面板|black panel", line, re.I) and not re.search(r"禁|不要|不得|避免|不烧|无黑块", line):
            warnings.append("nova overlay: review panel instructions")
            break
    if not re.search(r"1\.12|身高锁定|高出约半个头|nose-to-eye level", text):
        warnings.append("nova height lock: script/plan does not state 1.12 height ratio, Nova taller (add anchor sentence)")
    for line in text.splitlines():
        if re.search(r"禁止|不得|不要|无烧录|不烧录|禁烧录", line):
            continue
        if re.search(r"AI\s*生成标注全程|AI\s*标注全程|画面加\s*AI\s*标识|左上角[^\n]{0,12}AI生成|AILabel", line):
            errors.append("burned-in AI label banned (2026-12-23): " + line.strip()[:80])
            break

    if strict_v4:
        # 1. Chinese subtitle line length <= 16 chars (including punctuation) and density <= 4.2 chars/s
        zh_lines = []
        for lineno, raw in enumerate(text.splitlines(), 1):
            zm = re.match(r"^[ \t]*(?:中文|中文字幕|ZH)\s*[:：][ \t]*(.+)$", raw)
            if zm:
                zh_val = zm.group(1).strip()
                zh_lines.append((lineno, zh_val))
                for part in zh_val.split("\\N"):
                    if len(part.strip()) > 16:
                        errors.append(f"v4 zh-sub line {lineno}: {len(part.strip())} chars > 16 ({part.strip()})")
        if zh_lines:
            zh_chars = sum(len(re.sub(r"[\s，。！？、；：\"“”''…—·,.!?;:\\N]", "", z)) for _, z in zh_lines)
            density = zh_chars / max(float(total_sec), 1.0)
            if density > 4.2:
                errors.append(f"v4 zh-sub density {density:.2f} chars/s > 4.2 chars/s")
        # 2. Collectible/cheat-sheet first-quarter reveal check (<= 15.25s)
        cs_times = re.findall(r"(?:速查表|收藏表|cheat\s*sheet)[^\n]{0,40}?(\d+(?:\.\d+)?)\s*[-–—~]\s*(\d+(?:\.\d+)?)\s*[秒s]", text, re.I)
        cs_times += re.findall(r"(\d+(?:\.\d+)?)\s*[-–—~]\s*(\d+(?:\.\d+)?)\s*[秒s][^\n]{0,40}?(?:速查表|收藏表|cheat\s*sheet)", text, re.I)
        if cs_times:
            earliest_end = min(float(b) for _, b in cs_times)
            earliest_start = min(float(a) for a, _ in cs_times)
            if earliest_start > 15.25:
                errors.append(f"v4 cheat-sheet reveal starts at {earliest_start:.2f}s > 15.25s (first quarter)")
            elif earliest_end > 20.0:
                warnings.append(f"v4 cheat-sheet first reveal ends at {earliest_end:.2f}s; prefer <= 15.25s")
    return errors, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--product", default=None)
    ap.add_argument("--nova", action="store_true", help="Nova episode checks (hook/scale/height)")
    ap.add_argument("--genre", default="science", choices=["science", "satire"], help="episode genre mode")
    ap.add_argument("--strict-v4", action="store_true", help="enable v4 pre-flight subtitle & cheat-sheet timing gates")
    ap.add_argument("--opening-sfx-sec", type=float, default=0.0, help="opening SFX duration before L01")
    args = ap.parse_args()
    text = open(args.file, encoding="utf-8").read()
    if args.nova:
        errors, warnings = check_nova(
            text, genre=args.genre, strict_v4=args.strict_v4, opening_sfx_sec=args.opening_sfx_sec
        )
        segs = []
    else:
        errors, warnings, segs = check(text, args.product)
    if segs:
        total = segs[-1]["end"]
        chars = sum(s["dialogue_chars"] for s in segs)
        print("segments %d | total %ss | dialogue %d chars | avg %.1f/s" % (len(segs), total, chars, chars / max(total, 1)))
        for s in segs:
            print("  %3d-%3ds %s dialogue %d" % (s["start"], s["end"], s["name"], s["dialogue_chars"]))
    for w in warnings:
        print("WARN " + w)
    for e in errors:
        print("ERROR " + e)
    print("FAIL %d errors" % len(errors) if errors else ("REVIEW" if warnings else "PASS"))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
