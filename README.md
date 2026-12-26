# Podcast Repurposing Sample — free chapter extractor (MIT)

A single-file, offline Python tool that reads a podcast or YouTube caption file (VTT or SRT)
and prints candidate chapters as YouTube-ready `MM:SS Title` lines, plus a Podcasting 2.0
chapters JSON file with `--out`.

This is the **free MIT sample** from **The Podcast Repurposing Desk** — a transcript-to-assets
toolkit for solo podcasters and interview YouTubers.

- Full kit (chapters, clip windows with rebased SRT slices, show notes, 5-post thread skeleton,
  newsletter block, quote cards, 45-check QA linter): **https://junsailab.gumroad.com/l/podcast-repurposing-desk**
- No API keys, no network calls, standard library only, Python 3.9+.

## Run it

```bash
python3 chapter_extract.py examples/episode-raw.vtt
python3 chapter_extract.py your-episode.srt --min-chapter 90 --out chapters.json
```

Output on the included 6-minute sample episode (an original fictional show, "The Corner Booth",
written for this kit — `examples/chapter-sample.txt`):

```text
# examples/episode-raw.vtt · 120 cues · 05:58 · 5 chapters
00:00 Welcome Back to the Corner Booth
01:52 How the Page is Built
03:08 The First Batch of Loaves Started Coming Out on Time
04:18 Tell Us the Mistakes
05:25 Step Three, Cut it Until It Fits on One Page
```

## How the chapter score works

Every sentence boundary is scored:

`0.20 · pause + 0.35 · transition phrase + 0.22 · question + 0.45 · topic novelty + 0.05 · complete sentence`

Candidates are taken from the top down while they stay at least `--min-chapter` seconds apart
(default 60), capped at `--max-chapters` (12).
Chapter 1 is always `00:00`. Titles are the first informative statement of the chapter, with
leading discourse markers stripped.

## What the full kit adds

| | This free sample | The Podcast Repurposing Desk (full kit) |
|---|---|---|
| Caption cleaner (roll-ups, duplicates, empty / zero-length cues, overlaps) | – | ✓ |
| Chapters → Podcasting 2.0 JSON, YouTube list, CSV | ✓ | ✓ |
| 25–60 s clip windows with scores, opening line, rebased SRT slices | – | ✓ |
| Show notes, 5-post thread skeleton, newsletter block, quote cards (extractive) | – | ✓ |
| QA linter: 45 rule codes, pass/fail exit code | – | ✓ |
| English field guide (20 pages), 94 automated tests, recorded test log | – | ✓ |
| Sample episode before → after, 5 chapters · 5 clips · 8 quotes | chapters only | full folder |

## Licence

MIT — see `LICENSE`. The sample episode and its transcript are original fiction written for
this project; no third-party audio, show or trademark is used.
