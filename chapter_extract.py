#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
chapter_extract.py — free MIT sample from The Podcast Repurposing Desk.

Reads a podcast / YouTube caption file (VTT or SRT) and prints candidate chapters
as YouTube-ready "MM:SS Title" lines, plus a Podcasting 2.0 chapters JSON file.

    python3 chapter_extract.py examples/episode-raw.vtt
    python3 chapter_extract.py episode.srt --min-chapter 90 --out chapters.json

Python 3.9+, standard library only, no network. The full kit adds roll-up/duplicate
caption cleaning, clip-window scoring with rebased SRT slices, show notes, a 5-post
thread skeleton, a newsletter block, quote cards and a 45-check QA linter:
https://junsailab.gumroad.com/l/podcast-repurposing-desk
"""
import argparse
import html
import json
import math
import re
import sys

TRANSITION = [
    (r"\blet'?s (?:move|get|talk|start|go|begin|turn|dig|jump)\b", 1.0),
    (r"\b(?:the )?(?:first|second|third|fourth|next|last|final) (?:thing|question|step|part|rule|mistake|point)\b", 1.0),
    (r"\b(?:number one|number two|number three|step one|step two|step three)\b", 0.9),
    (r"\b(?:what|how) (?:about|was|changed|happened|did you do|do you)\b", 0.75),
    (r"\btell (?:us|me)\b", 0.9),
    (r"\bwhat (?:was|were|is|are) (?:the|your)\b", 0.7),
    (r"\banother (?:thing|one|rule|mistake|part)\b", 0.8),
    (r"\bthat (?:brings|leads) (?:us|me) to\b", 0.9),
    (r"\bso (?:what|how|why|where|did|do|does)\b", 0.6),
    (r"\bto wrap up\b", 0.9),
    (r"\bgive (?:listeners|us|people)\b", 0.8),
]
STOP = set("""a an the and or but if then than so because as of to in on at by for with from into over under
about between out up down off again here there when where why how all any both each few more most other
some such no nor not only own same too very can will just don should now is are was were be been being
have has had having do does did doing would could might must shall may i you he she it we they me him
her us them my your his its our their this that these those what which who whom whose am s t re ve ll
d m o y""".split())
SMALL = {"a", "an", "the", "and", "or", "but", "of", "in", "on", "at", "to", "for", "with", "from",
         "by", "as", "is", "was", "are", "were", "be", "it", "its", "that", "this", "if", "per"}
FILLER = ("so", "and", "but", "well", "okay", "ok", "right", "yeah", "yes", "now", "then", "actually",
          "exactly", "sure", "oh", "um", "uh", "alright")
MARK = re.compile(r"^(?:(?:let'?s|let us)\s+(?:get into|talk about|move on to|start with|dig into|look at)\s+"
                  r"|(?:so[, ]+)?(?:what|how)\s+about\s+|tell (?:us|me) about\s+"
                  r"|(?:the\s+)?(?:first|second|third|next|last|final)\s+(?:thing|mistake|question|rule|step|part)\s+is\s+)", re.I)


def ts(s):
    m = re.match(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:[.,](\d{1,3}))?\s*$", s)
    if not m:
        raise ValueError("bad timestamp %r" % s)
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int((m.group(4) or "0").ljust(3, "0")[:3]) / 1000.0


def mmss(sec):
    t = int(sec + 1e-6)
    return "%02d:%02d" % (t // 60, t % 60)


def parse(text):
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    cues = []
    for blk in re.split(r"\n\s*\n", text):
        lines = blk.split("\n")
        ti = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if ti is None or lines[0].strip().startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        left, right = lines[ti].split("-->", 1)
        try:
            start, end = ts(left.strip().split()[-1]), ts(right.strip().split()[0])
        except ValueError:
            continue
        body = " ".join(l.strip() for l in lines[ti + 1:] if l.strip())
        body = re.sub(r"<[^>]+>", "", body)
        body = re.sub(r"\s+", " ", html.unescape(body)).strip()
        body = re.sub(r"^[A-Z][A-Za-z0-9 .'\-]{0,23}:\s+", "", body)  # SRT "Speaker: text" prefix
        if body:
            cues.append((start, end, body))
    cues.sort(key=lambda c: c[0])
    return cues


def kw(text):
    return {w for w in re.findall(r"[a-z][a-z'\-]+", text.lower()) if len(w) >= 3 and w not in STOP}


def title_for(cues, i):
    pool = []
    for s, e, t in cues[i:i + 4]:
        pool.extend(p.strip() for p in re.split(r"(?<=[.!?])\s+", t) if p.strip())
        if len(pool) >= 4:
            break
    for s in pool:
        s = s.strip("\u201c\u201d\"' ").rstrip(" .,:;")
        s2 = MARK.sub("", s).strip()
        if len(s2) >= 12:
            s = s2
        words = s.split()
        while words and re.sub(r"[^a-z]", "", words[0].lower()) in FILLER and len(words) > 3:
            words = words[1:]
        s = " ".join(words).rstrip(" .,:;")
        if 14 <= len(s) <= 60 and not s.endswith("?"):
            return " ".join((w.lower() if (k > 0 and w.lower() in SMALL) else w[:1].upper() + w[1:].lower())
                            for k, w in enumerate(s.split()))
    return "Section %d" % (i + 1)


def chapters(cues, min_gap=60.0, max_ch=12, thresh=0.30):
    n = len(cues)
    total = cues[-1][1]
    kws = [kw(c[2]) for c in cues]
    cands = []
    for i in range(1, n):
        gap = max(0.0, cues[i][0] - cues[i - 1][1])
        prev_done = bool(re.search(r"[.!?][\"')\]]*$", cues[i - 1][2].strip()))
        if not prev_done and gap < 0.8:
            continue
        t = cues[i][0]
        after = set().union(*[kws[k] for k in range(i, n) if cues[k][0] <= t + 35.0]) if kws[i:] else set()
        before = set().union(*[kws[k] for k in range(i - 1, -1, -1) if cues[k][0] >= t - 35.0]) if kws[:i] else set()
        jac = len(after & before) / len(after | before) if (after and before) else 1.0
        novelty = max(0.0, min(1.0, (1.0 - jac - 0.45) / 0.40))
        trans = max([w for p, w in TRANSITION if re.search(p, cues[i][2].lower())] or [0.0])
        q = 1.0 if cues[i][2].strip().endswith("?") else 0.0
        score = 0.20 * min(gap / 1.5, 1.0) + 0.35 * trans + 0.22 * q + 0.45 * novelty + 0.05 * prev_done
        cands.append((score, i))
    picked = {0}
    for score, i in sorted(cands, reverse=True):
        if score < thresh or len(picked) >= max_ch or cues[i][0] < 20.0:
            continue
        if all(abs(cues[i][0] - cues[p][0]) >= min_gap for p in picked):
            picked.add(i)
    if len(picked) < 3 and total >= 150:
        for score, i in sorted(cands, reverse=True):
            if len(picked) >= 3:
                break
            if score >= 0.12 and cues[i][0] >= 20.0 and all(abs(cues[i][0] - cues[p][0]) >= min_gap / 2 for p in picked):
                picked.add(i)
    out, used = [], set()
    for n_, i in enumerate(sorted(picked, key=lambda k: cues[k][0])):
        start = 0 if n_ == 0 else int(round(cues[i][0]))
        title = title_for(cues, i)
        base, k = title, 2
        while title.lower() in used:
            title = "%s (%d)" % (base, k)
            k += 1
        used.add(title.lower())
        out.append({"startTime": start, "title": title, "score": round(next((s for s, j in cands if j == i), 0.0), 2)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Transcript (VTT/SRT) -> chapter candidates. Free MIT sample.")
    ap.add_argument("input")
    ap.add_argument("--min-chapter", type=float, default=60.0)
    ap.add_argument("--max-chapters", type=int, default=12)
    ap.add_argument("--out", default="", help="write Podcasting 2.0 chapters JSON here")
    a = ap.parse_args(argv)
    with open(a.input, encoding="utf-8", errors="replace") as fh:
        cues = parse(fh.read())
    if not cues:
        print("no cues found in %s" % a.input)
        return 1
    chs = chapters(cues, a.min_chapter, a.max_chapters)
    print("# %s · %d cues · %s · %d chapters" % (a.input, len(cues), mmss(cues[-1][1]), len(chs)))
    for c in chs:
        print("%s %s" % (mmss(c["startTime"]), c["title"]))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump({"version": "1.2.0",
                       "chapters": [{"startTime": c["startTime"], "title": c["title"]} for c in chs]},
                      fh, ensure_ascii=False, indent=2)
        print("wrote %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
