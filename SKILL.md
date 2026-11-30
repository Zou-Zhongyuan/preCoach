---
name: presentation-rehearsal
description: >-
  Transform a structured Markdown presentation script (or slide notes + Q&A) into a
  self-contained, offline single-file HTML rehearsal studio (`PreCoach`) featuring a
  live pacing stopwatch, full/short duration toggle, bilingual hide/show mode, Web
  Speech API English read-along and pronunciation audio, Q&A self-quiz masking,
  scroll-spy navigation, and optional side-by-side slide split-screen via cua-driver.
  Use when the user asks to prepare a presentation rehearsal view, practice slides with
  speaking notes side by side, or convert a speech script into an interactive teleprompter.
---

# Presentation Rehearsal Studio (`presentation-rehearsal`)

Turn any presentation script Markdown into an interactive, split-screen-ready HTML rehearsal studio with zero external dependencies.

## Quick CLI Usage

```bash
python3 scripts/build_rehearsal.py <input_script.md> -o <output_rehearsal.html> \
  --title "Pitch Rehearsal" --full-min 5 --short-min 3
```

Arguments:
- `<input_script.md>`: Structured Markdown speech script (see format below).
- `-o / --output`: Destination `.html` file path.
- `--title`: Browser `<title>` and header label (defaults to the Markdown H1 heading).
- `--full-min`: Target duration in minutes for full mode (amber warning at 90%, red at 100%; default `5`).
- `--short-min`: Target duration in minutes for trimmed short mode (default `3`).
- `--wpm`: Speaking rate in words per minute used to estimate duration (default `135`).

## Expected Markdown Structure

The parser accepts bilingual or English-only rehearsal scripts structured with standard headings:

- **Top metadata bullets** (before the first `---` or `##`): `- **Key**：Value`
- **Slide sections**: `### Slide N — <Title>` (or `### Slide N: <Title>`)
  - Optional callouts: `> **目标时长**：...` / `> **Duration**：...`, `> **本页关键词**：...` / `> **Keywords**：...`
  - Optional stage/gesture cues under `**[台风 / 指图动作]**` or `**[Gesture]**`
  - `**English Script:**` followed by `> ...` blockquote paragraphs. Mark cuttable sentences/paragraphs for short-time mode with `` `[可略]` `` or `[OPTIONAL]`.
  - Optional `**中文大意对照：**` (or `**Notes:**`) followed by `> ...` blockquote paragraphs.
- **Pocket Cue Card section** (`## ...速记卡...` or `## ...Cue Card...`): standard Markdown pipe table.
- **Pronunciation section** (`## ...发音...` or `## ...Pronunciation...`): bullets like `- **word** \`/ipa/\`（tip）`.
- **Q&A section** (`## ...Q&A...`): `### Q1: <Question>` with `- **English Answer:**` (`> "..."`) and optional `- **中文要点**：...`.

## Interactive Rehearsal Features in the Output HTML

- **Pacing Stopwatch**: Start/Pause (`Space`) and Reset (`R`), shifting to amber near 90% and red at 100% of the active mode's target minutes.
- **Full / Short Mode (`M`)**: Toggles `.optional` (`[可略]`) segments and recalculates live spoken word count & estimated minutes.
- **Bilingual / English-Only Toggle**: Hides Chinese translations/gists for pure-English dry runs.
- **Offline Voice Practice (`🔊`)**: Per-slide slow (`0.85x`) & normal (`1.0x`) read-along plus per-word pronunciation playback using browser `window.speechSynthesis`.
- **Q&A Self-Quiz Mode**: Masks answers behind click-to-reveal cards so presenters can test recall before Q&A.
- **Reading Comfort**: Adjustable font size (`A-` / `A+`), light/dark theme toggle, reading progress bar, and Scroll-Spy active pill highlights (`1`–`9`, `Q`).

## Optional Side-by-Side Slide Pairing (macOS + `cua-driver`)

1. Open the slide deck (`.pptx` / `.pdf`) on the left half of the display and the generated `.html` rehearsal studio in Safari/Chrome on the right half (~600 px width works cleanly).
2. If macOS **Stage Manager** (`com.apple.WindowManager GloballyEnabled = 1`) is enabled, group both windows into the same Stage first (reveal the left thumbnail strip, then `Shift`-click the browser thumbnail) before calling `set_window_frame` so both stay simultaneously visible.
