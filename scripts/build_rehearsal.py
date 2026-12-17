#!/usr/bin/env python3
"""Build a self-contained, offline interactive HTML presentation rehearsal studio.

Parses a structured Markdown speech script (slides, optional trimmed segments,
gesture cues, bilingual notes, cue-card table, pronunciation list, and Q&A bank)
and generates a split-screen-friendly HTML rehearsal tool with a pacing timer,
Web Speech API audio practice, Q&A self-quiz masking, and dark mode.
"""

from __future__ import annotations

import argparse
import dataclasses
import html
import json
import math
import pathlib
import re
import sys
from typing import List, Optional, Tuple


OPTIONAL_TOKEN_RE = re.compile(r"(?:`\[可略\]`|\[可略\]|`\[OPTIONAL\]`|\[OPTIONAL\])")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[-'.][A-Za-z0-9]+)*")


@dataclasses.dataclass
class SlideItem:
    number: int
    title: str
    duration: str = ""
    keywords: List[str] = dataclasses.field(default_factory=list)
    gestures: List[str] = dataclasses.field(default_factory=list)
    en_paragraphs: List[str] = dataclasses.field(default_factory=list)
    zh_paragraphs: List[str] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class VocabItem:
    word: str
    ipa: str
    tip: str


@dataclasses.dataclass
class QAItem:
    label: str
    question: str
    answer_en: str
    gist_zh: str = ""


@dataclasses.dataclass
class RehearsalDoc:
    heading: str
    meta: List[Tuple[str, str]]
    slides: List[SlideItem]
    cue_headers: List[str]
    cue_rows: List[List[str]]
    vocab: List[VocabItem]
    qas: List[QAItem]


def clean_inline_code_ticks(text: str) -> str:
    return re.sub(r"`([^`]+)`", r"\1", text.strip())


def render_inline(text: str) -> str:
    """Escape raw HTML, then render safe inline markdown (**bold**, *italic*, `code`)."""
    escaped = html.escape(text, quote=True)
    # Protect inline code first so asterisks inside code aren't italicized
    code_spans: List[str] = []

    def _save_code(match: re.Match[str]) -> str:
        code_spans.append(f"<code>{match.group(1)}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    escaped = re.sub(r"`([^`]+)`", _save_code, escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    for idx, snippet in enumerate(code_spans):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", snippet)
    return escaped


def render_optional_paragraph(raw_para: str, tag_label: str = "可略", show_tag: bool = True) -> Tuple[str, bool]:
    """Render a paragraph that may be wholly or partially marked [可略] / [OPTIONAL].

    Returns (html_string, is_fully_optional).
    """
    m = OPTIONAL_TOKEN_RE.search(raw_para)
    if not m:
        return f"<p>{render_inline(raw_para)}</p>", False

    prefix = raw_para[: m.start()].strip()
    rest = OPTIONAL_TOKEN_RE.sub("", raw_para[m.end() :]).strip()
    tag_html = f'<span class="opt-tag">{html.escape(tag_label)}</span> ' if show_tag else ""

    if not prefix:
        return f'<p class="optional">{tag_html}{render_inline(rest)}</p>', True

    return (
        f'<p>{render_inline(prefix)} <span class="optional">{tag_html}{render_inline(rest)}</span></p>',
        False,
    )


def strip_markdown_for_speech(text: str) -> str:
    text = OPTIONAL_TOKEN_RE.sub("", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def count_words_for_slide(slide: SlideItem) -> Tuple[int, int]:
    """Return (full_words, short_words) for one slide."""
    full_total = 0
    short_total = 0
    for para in slide.en_paragraphs:
        m = OPTIONAL_TOKEN_RE.search(para)
        if not m:
            wc = len(WORD_RE.findall(strip_markdown_for_speech(para)))
            full_total += wc
            short_total += wc
        else:
            prefix = strip_markdown_for_speech(para[: m.start()])
            rest = strip_markdown_for_speech(para[m.end() :])
            wc_prefix = len(WORD_RE.findall(prefix))
            wc_rest = len(WORD_RE.findall(rest))
            full_total += wc_prefix + wc_rest
            short_total += wc_prefix
    return full_total, short_total


def parse_markdown(md_text: str) -> RehearsalDoc:
    lines = md_text.splitlines()
    heading = "Presentation Rehearsal"
    meta: List[Tuple[str, str]] = []
    slides: List[SlideItem] = []
    cue_headers: List[str] = []
    cue_rows: List[List[str]] = []
    vocab: List[VocabItem] = []
    qas: List[QAItem] = []

    section = "header"
    current_slide: Optional[SlideItem] = None
    slide_sub = ""
    current_qa: Optional[QAItem] = None
    qa_sub = ""

    def flush_slide() -> None:
        nonlocal current_slide, slide_sub
        if current_slide is not None:
            slides.append(current_slide)
            current_slide = None
            slide_sub = ""

    def flush_qa() -> None:
        nonlocal current_qa, qa_sub
        if current_qa is not None:
            qas.append(current_qa)
            current_qa = None
            qa_sub = ""

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("# ") and heading == "Presentation Rehearsal":
            heading = stripped[2:].strip()
            continue

        if stripped.startswith("## "):
            flush_slide()
            flush_qa()
            h2 = stripped[3:].strip()
            lower_h2 = h2.lower()
            if "逐页" in h2 or "slides" in lower_h2 or "script" in lower_h2:
                section = "slides"
            elif "速记" in h2 or "cue" in lower_h2:
                section = "cue"
            elif "发音" in h2 or "pronunciation" in lower_h2 or "vocab" in lower_h2:
                section = "vocab"
            elif "q&a" in lower_h2 or "提问" in h2 or "问答" in h2:
                section = "qa"
            else:
                section = "other"
            continue

        if section == "header":
            if stripped == "---":
                section = "other"
                continue
            m_meta = re.match(r"^-\s+\*\*([^*]+)\*\*[：:]\s*(.+)$", stripped)
            if m_meta:
                meta.append((m_meta.group(1).strip(), m_meta.group(2).strip()))
            continue

        if section == "slides":
            m_slide = re.match(r"^###\s+Slide\s+(\d+)\s*[—–\-:]\s*(.+)$", stripped, re.I)
            if m_slide:
                flush_slide()
                current_slide = SlideItem(
                    number=int(m_slide.group(1)),
                    title=m_slide.group(2).strip(),
                )
                continue

            if current_slide is None:
                continue

            m_dur = re.match(r"^>\s*\*\*(?:目标时长|Duration)\*\*[：:]\s*(.+)$", stripped, re.I)
            if m_dur:
                current_slide.duration = clean_inline_code_ticks(m_dur.group(1))
                continue

            m_kw = re.match(r"^>\s*\*\*(?:本页关键词|Keywords)\*\*[：:]\s*(.+)$", stripped, re.I)
            if m_kw:
                kws = re.findall(r"`([^`]+)`", m_kw.group(1))
                if not kws:
                    kws = [k.strip() for k in re.split(r"[·,|]", m_kw.group(1)) if k.strip()]
                current_slide.keywords = kws
                continue

            if re.match(r"^\*\*\[(?:台风|指图|Gesture).*?\]\*\*", stripped, re.I):
                slide_sub = "gesture"
                continue
            if re.match(r"^\*\*(?:English Script|Spoken Script)[：:]?\*\*$", stripped, re.I):
                slide_sub = "en"
                continue
            if re.match(r"^\*\*(?:中文大意对照|中文对照|Notes)[：:]?\*\*$", stripped, re.I):
                slide_sub = "zh"
                continue

            if slide_sub == "gesture" and stripped.startswith("- "):
                current_slide.gestures.append(stripped[2:].strip())
            elif slide_sub == "en" and stripped.startswith(">"):
                content = stripped[1:].strip()
                if content:
                    current_slide.en_paragraphs.append(content)
            elif slide_sub == "zh" and stripped.startswith(">"):
                content = stripped[1:].strip()
                if content:
                    current_slide.zh_paragraphs.append(content)
            continue

        if section == "cue":
            if stripped.startswith("|") and stripped.endswith("|"):
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                if all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                    continue
                if not cue_headers:
                    cue_headers = cells
                else:
                    cue_rows.append(cells)
            continue

        if section == "vocab":
            m_voc = re.match(r"^-\s+\*\*([^*]+)\*\*\s+`([^`]+)`\s*[（(]([^）)]+)[）)]", stripped)
            if m_voc:
                vocab.append(
                    VocabItem(
                        word=m_voc.group(1).strip(),
                        ipa=m_voc.group(2).strip(),
                        tip=m_voc.group(3).strip(),
                    )
                )
            else:
                m_voc2 = re.match(r"^-\s+\*\*([^*]+)\*\*\s+`([^`]+)`\s*(.*)$", stripped)
                if m_voc2:
                    vocab.append(
                        VocabItem(
                            word=m_voc2.group(1).strip(),
                            ipa=m_voc2.group(2).strip(),
                            tip=m_voc2.group(3).strip(" ()（）-:："),
                        )
                    )
            continue

        if section == "qa":
            m_q = re.match(r"^###\s+(Q\d+)[：:]\s*(.+)$", stripped, re.I)
            if m_q:
                flush_qa()
                current_qa = QAItem(label=m_q.group(1).upper(), question=m_q.group(2).strip(), answer_en="")
                qa_sub = ""
                continue
            if current_qa is None:
                continue
            if re.match(r"^-\s+\*\*(?:English Answer|Answer)[：:]?\*\*$", stripped, re.I):
                qa_sub = "en"
                continue
            m_zh_qa = re.match(r"^-\s+\*\*(?:中文要点|Gist)[：:]?\*\*[：:]?\s*(.+)$", stripped, re.I)
            if m_zh_qa:
                current_qa.gist_zh = m_zh_qa.group(1).strip()
                qa_sub = "zh"
                continue
            if qa_sub == "en" and stripped.startswith(">"):
                ans = stripped[1:].strip()
                if ans.startswith('"') and ans.endswith('"') and len(ans) >= 2:
                    ans = ans[1:-1]
                current_qa.answer_en = (current_qa.answer_en + " " + ans).strip()

    flush_slide()
    flush_qa()
    return RehearsalDoc(
        heading=heading,
        meta=meta,
        slides=slides,
        cue_headers=cue_headers,
        cue_rows=cue_rows,
        vocab=vocab,
        qas=qas,
    )


def build_html(
    doc: RehearsalDoc,
    title: Optional[str] = None,
    full_min: float = 5.0,
    short_min: float = 3.0,
    wpm: int = 135,
) -> str:
    for name, minutes in (("full-min", full_min), ("short-min", short_min)):
        if not math.isfinite(minutes * 60) or minutes * 60 < 1:
            raise ValueError(f"--{name} must be finite and at least one second")
    if wpm <= 0:
        raise ValueError("--wpm must be positive")
    page_title = title or doc.heading
    full_words_total = 0
    short_words_total = 0

    slides_html: List[str] = []
    nav_pills: List[str] = []

    for slide in doc.slides:
        fw, sw = count_words_for_slide(slide)
        full_words_total += fw
        short_words_total += sw

        sid = f"s{slide.number}"
        nav_pills.append(f'<a class="nav-pill" data-target="{sid}" href="#{sid}">S{slide.number}</a>')

        kw_html = "".join(f"<code>{html.escape(k)}</code>" for k in slide.keywords)
        kw_block = f'<div class="keywords">关键词：{kw_html}</div>' if kw_html else ""

        gesture_text = " ".join(slide.gestures)
        gesture_block = (
            f'<div class="gesture"><strong>[台风 / 指图动作]</strong> {render_inline(gesture_text)}</div>'
            if gesture_text
            else ""
        )

        en_full_speech = " ".join(strip_markdown_for_speech(p) for p in slide.en_paragraphs)
        en_short_parts: List[str] = []
        for p in slide.en_paragraphs:
            m = OPTIONAL_TOKEN_RE.search(p)
            if not m:
                en_short_parts.append(strip_markdown_for_speech(p))
            else:
                prefix = strip_markdown_for_speech(p[: m.start()])
                if prefix:
                    en_short_parts.append(prefix)
        en_short_speech = " ".join(en_short_parts)

        en_html = "\n        ".join(render_optional_paragraph(p, "可略", show_tag=True)[0] for p in slide.en_paragraphs)
        zh_html = "\n        ".join(render_optional_paragraph(p, "可略", show_tag=False)[0] for p in slide.zh_paragraphs)
        zh_block = f'<div class="zh">\n        {zh_html}\n      </div>' if slide.zh_paragraphs else ""

        dur_badge = f'<span class="time-badge">{html.escape(slide.duration)}</span>' if slide.duration else ""

        slides_html.append(
            f"""    <section id="{sid}" class="card slide-card" data-section="{sid}" data-speech-full="{html.escape(en_full_speech, quote=True)}" data-speech-short="{html.escape(en_short_speech, quote=True)}">
      <div class="slide-head">
        <h2 class="slide-title">Slide {slide.number} — {html.escape(slide.title)}</h2>
        <div class="slide-actions">
          {dur_badge}
          <button class="speak-btn" type="button" data-rate="0.85" title="慢速英文朗读">🔊 0.85x</button>
          <button class="speak-btn" type="button" data-rate="1.0" title="常速英文朗读">🔊 1.0x</button>
        </div>
      </div>
      {kw_block}
      {gesture_block}
      <div class="en-script">
        {en_html}
      </div>
      {zh_block}
    </section>"""
        )

    cue_section = ""
    if doc.cue_headers and doc.cue_rows:
        nav_pills.append('<a class="nav-pill" data-target="cue" href="#cue">速记卡</a>')
        ths = "".join(f"<th>{render_inline(h)}</th>" for h in doc.cue_headers)
        trs = []
        for row in doc.cue_rows:
            tds = "".join(f"<td>{render_inline(cell)}</td>" for cell in row)
            trs.append(f"<tr>{tds}</tr>")
        cue_section = f"""    <section id="cue" class="card" data-section="cue">
      <h2 class="section-title">上台一页速记卡（瞄一眼即可脱稿）</h2>
      <table>
        <thead><tr>{ths}</tr></thead>
        <tbody>{"".join(trs)}</tbody>
      </table>
    </section>"""

    vocab_section = ""
    if doc.vocab:
        nav_pills.append('<a class="nav-pill" data-target="vocab" href="#vocab">发音</a>')
        cards = []
        for item in doc.vocab:
            cards.append(
                f'<div class="vocab-item">'
                f'<div class="vocab-top"><span><strong>{html.escape(item.word)}</strong> <code>{html.escape(item.ipa)}</code></span>'
                f'<button class="word-speak" type="button" data-word="{html.escape(item.word, quote=True)}" title="点击听发音">🔊</button></div>'
                f'<div class="vocab-tip">{html.escape(item.tip)}</div>'
                f'</div>'
            )
        vocab_section = f"""    <section id="vocab" class="card" data-section="vocab">
      <h2 class="section-title">易卡壳英文词发音提示（点击 🔊 跟读）</h2>
      <div class="vocab-grid">{"".join(cards)}</div>
    </section>"""

    qa_section = ""
    if doc.qas:
        nav_pills.append('<a class="nav-pill" data-target="qa" href="#qa">Q&amp;A</a>')
        qa_cards = []
        for qa in doc.qas:
            gist_html = f'<div class="zh">{render_inline(qa.gist_zh)}</div>' if qa.gist_zh else ""
            qa_cards.append(
                f'<div class="qa-item">'
                f'<div class="qa-q-row">'
                f'<div class="qa-q">{html.escape(qa.label)}: {render_inline(qa.question)}</div>'
                f'<button class="qa-reveal-btn" type="button">点击揭晓回答</button>'
                f'</div>'
                f'<div class="qa-answer-wrap">'
                f'<p class="qa-a">"{render_inline(qa.answer_en)}"</p>'
                f'{gist_html}'
                f'</div>'
                f'</div>'
            )
        qa_section = f"""    <section id="qa" class="card" data-section="qa">
      <div class="qa-head">
        <h2 class="section-title">老师高频提问 Q&amp;A（共 {len(doc.qas)} 题）</h2>
        <span class="qa-hint">开启顶部「Q&amp;A 自测」可先遮住答案自己试答</span>
      </div>
      {"".join(qa_cards)}
    </section>"""

    meta_items = [f"<span><strong>{html.escape(k)}</strong>：{render_inline(v)}</span>" for k, v in doc.meta[:4]]
    meta_html = " · ".join(meta_items) if meta_items else f"<strong>{html.escape(page_title)}</strong>"

    config_json = json.dumps(
        {
            "fullWords": full_words_total,
            "shortWords": short_words_total,
            "fullWarnSec": int(round(full_min * 60 * 0.9)),
            "fullLimitSec": int(round(full_min * 60)),
            "shortWarnSec": int(round(short_min * 60 * 0.9)),
            "shortLimitSec": int(round(short_min * 60)),
            "fullLabel": f"完整 {full_min:g} 分钟",
            "shortLabel": f"精简 {short_min:g} 分钟",
            "wpm": wpm,
            "slideCount": len(doc.slides),
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(page_title)}</title>
  <style>
    :root {{
      --bg: #f5f7fa;
      --card: #ffffff;
      --ink: #111827;
      --muted: #6b7280;
      --border: #e5e7eb;
      --accent: #2563eb;
      --accent-soft: #eff6ff;
      --warn: #d97706;
      --danger: #dc2626;
      --gesture-bg: #fffbeb;
      --gesture-border: #fde68a;
      --gesture-ink: #92400e;
      --zh-bg: #f8fafc;
      --zh-ink: #475569;
      --code-bg: #f3f4f6;
      --script-size: 16px;
    }}
    body.dark {{
      --bg: #0f172a;
      --card: #1e293b;
      --ink: #f1f5f9;
      --muted: #94a3b8;
      --border: #334155;
      --accent: #60a5fa;
      --accent-soft: #1e3a5f;
      --warn: #fbbf24;
      --danger: #f87171;
      --gesture-bg: #2e2412;
      --gesture-border: #78350f;
      --gesture-ink: #fde68a;
      --zh-bg: #0f172a;
      --zh-ink: #cbd5e1;
      --code-bg: #334155;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Helvetica Neue", Arial, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.65;
      font-size: 15px;
      transition: background 0.2s ease, color 0.2s ease;
    }}
    .progress-track {{
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      height: 3px;
      background: transparent;
      z-index: 200;
    }}
    .progress-fill {{
      height: 100%;
      width: 0%;
      background: var(--accent);
      transition: width 0.1s linear;
    }}
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 100;
      background: color-mix(in srgb, var(--card) 94%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 10px 14px 9px;
      box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
    }}
    .controls-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      margin-bottom: 7px;
    }}
    .timer-box {{
      flex-wrap: wrap;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      background: var(--code-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 3px 7px;
    }}
    .timer-display {{
      font-variant-numeric: tabular-nums;
      font-weight: 700;
      font-size: 17px;
      min-width: 52px;
      text-align: center;
    }}
    .timer-budget {{ font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }}
    .timer-display.red + .timer-budget {{ color: var(--danger); }}
    @media (prefers-reduced-motion: reduce) {{
      html {{ scroll-behavior: auto; }}
      * {{ transition: none !important; }}
    }}
    .timer-display.amber {{ color: var(--warn); }}
    .timer-display.red {{ color: var(--danger); }}
    button {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--ink);
      border-radius: 7px;
      padding: 4px 9px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    button:hover {{ filter: brightness(0.95); }}
    button.primary {{
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }}
    button.active-toggle {{
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }}
    .nav-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 5px;
    }}
    .nav-pill {{
      display: inline-block;
      text-decoration: none;
      font-size: 12px;
      font-weight: 600;
      color: var(--muted);
      background: var(--code-bg);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 2px 9px;
      transition: all 0.15s ease;
    }}
    .nav-pill:hover, .nav-pill.current {{
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }}
    .word-stat {{
      margin-left: auto;
      font-size: 12px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }}
    .container {{
      max-width: 740px;
      margin: 0 auto;
      padding: 14px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 18px;
      margin-bottom: 14px;
      scroll-margin-top: calc(var(--bar-height, 90px) + 8px);
    }}
    .meta-banner {{
      font-size: 13px;
      color: var(--muted);
    }}
    .meta-banner strong {{ color: var(--ink); }}
    .shortcuts-tip {{
      margin-top: 6px;
      font-size: 12px;
      color: var(--muted);
    }}
    code {{
      background: var(--code-bg);
      color: var(--ink);
      padding: 1px 5px;
      border-radius: 5px;
      font-size: 0.88em;
    }}
    .slide-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 8px;
      margin-bottom: 10px;
    }}
    .slide-title {{
      margin: 0;
      font-size: 17px;
      font-weight: 700;
    }}
    .slide-actions {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 5px;
    }}
    .time-badge {{
      font-size: 12px;
      font-weight: 700;
      color: var(--accent);
      background: var(--accent-soft);
      border-radius: 999px;
      padding: 2px 9px;
    }}
    .speak-btn, .word-speak {{
      padding: 2px 7px;
      font-size: 11.5px;
    }}
    .speak-btn.speaking {{
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }}
    .keywords {{
      font-size: 12.5px;
      color: var(--muted);
      margin-bottom: 10px;
    }}
    .keywords code {{ margin-right: 4px; }}
    .gesture {{
      background: var(--gesture-bg);
      border: 1px solid var(--gesture-border);
      color: var(--gesture-ink);
      border-radius: 8px;
      padding: 7px 10px;
      font-size: 13px;
      margin-bottom: 12px;
    }}
    .en-script {{
      font-size: var(--script-size);
      line-height: 1.72;
    }}
    .en-script p {{ margin: 0 0 10px 0; }}
    .en-script p:last-child {{ margin-bottom: 0; }}
    .opt-tag {{
      display: inline-block;
      font-size: 11px;
      font-weight: 700;
      color: var(--muted);
      background: var(--code-bg);
      border-radius: 4px;
      padding: 0 5px;
      margin-right: 4px;
      vertical-align: 1px;
    }}
    .zh {{
      margin-top: 10px;
      padding: 9px 12px;
      background: var(--zh-bg);
      border-left: 3px solid var(--border);
      border-radius: 0 8px 8px 0;
      font-size: 13.5px;
      color: var(--zh-ink);
    }}
    .zh p {{ margin: 0 0 6px 0; }}
    .zh p:last-child {{ margin-bottom: 0; }}
    body.mode-short .optional {{ display: none; }}
    body.hide-zh .zh {{ display: none; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
    }}
    th, td {{
      border: 1px solid var(--border);
      padding: 7px 9px;
      text-align: left;
      vertical-align: top;
    }}
    th {{ background: var(--code-bg); font-weight: 700; }}
    .vocab-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
      gap: 8px;
      font-size: 13.5px;
    }}
    .vocab-item {{
      background: var(--zh-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
    }}
    .vocab-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 6px;
      margin-bottom: 3px;
    }}
    .vocab-tip {{ font-size: 12.5px; color: var(--muted); }}
    .qa-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      margin-bottom: 12px;
    }}
    .qa-hint {{ font-size: 12px; color: var(--muted); }}
    .section-title {{ margin: 0; font-size: 17px; font-weight: 700; }}
    .qa-item {{
      border-top: 1px solid var(--border);
      padding-top: 12px;
      margin-top: 12px;
    }}
    .qa-item:first-of-type {{ border-top: none; padding-top: 0; margin-top: 0; }}
    .qa-q-row {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
      margin-bottom: 6px;
    }}
    .qa-q {{ font-weight: 700; }}
    .qa-a {{ margin: 0; font-size: var(--script-size); }}
    .qa-reveal-btn {{ display: none; flex-shrink: 0; font-size: 12px; }}
    body.qa-quiz .qa-item:not(.revealed) .qa-answer-wrap {{ display: none; }}
    body.qa-quiz .qa-item:not(.revealed) .qa-reveal-btn {{ display: inline-block; }}
    footer {{
      text-align: center;
      font-size: 12px;
      color: var(--muted);
      padding: 8px 0 24px;
    }}
  </style>
</head>
<body>
  <div class="progress-track"><div id="progressFill" class="progress-fill"></div></div>
  <header class="topbar">
    <div class="controls-row">
      <div class="timer-box">
        <span id="timer" class="timer-display" role="timer" aria-label="已用时间">00:00</span>
        <span id="timeBudget" class="timer-budget"></span>
        <button id="toggleTimer" class="primary" type="button">开始计时</button>
        <button id="resetTimer" type="button">重置</button>
      </div>
      <button id="toggleMode" type="button">完整 {full_min:g} 分钟</button>
      <button id="toggleZh" type="button">显示中文</button>
      <button id="toggleQaQuiz" type="button">Q&amp;A 自测</button>
      <button id="fontDown" type="button" title="缩小字号">A-</button>
      <button id="fontUp" type="button" title="放大字号">A+</button>
      <button id="toggleTheme" type="button" title="切换明暗主题">🌙 护眼</button>
    </div>
    <nav class="nav-row" aria-label="快捷跳转">
      {" ".join(nav_pills)}
      <span id="wordStat" class="word-stat"></span>
    </nav>
  </header>

  <main class="container">
    <section class="card meta-banner">
      <div>{meta_html}</div>
      <div class="shortcuts-tip">快捷键：<code>Space</code> 开始/暂停计时 · <code>R</code> 重置 · <code>M</code> 切完整/精简 · <code>1-{min(9, max(1, len(doc.slides)))}</code> 跳页 · <code>Q</code> 跳 Q&amp;A</div>
    </section>

{chr(10).join(slides_html)}
{cue_section}
{vocab_section}
{qa_section}
    <footer>Built with PreCoach · Offline Rehearsal Studio</footer>
  </main>

  <script>
    (function () {{
      const CFG = {config_json};
      let elapsedMs = 0;
      let startedAt = null;
      const budgetEl = document.getElementById("timeBudget");
      let timerId = null;
      let isShort = false;
      let hideZh = false;
      let qaQuiz = false;
      let fontSize = 16;
      let activeSpeakBtn = null;

      const timerEl = document.getElementById("timer");
      const toggleTimerBtn = document.getElementById("toggleTimer");
      const resetTimerBtn = document.getElementById("resetTimer");
      const toggleModeBtn = document.getElementById("toggleMode");
      const toggleZhBtn = document.getElementById("toggleZh");
      const toggleQaQuizBtn = document.getElementById("toggleQaQuiz");
      const toggleThemeBtn = document.getElementById("toggleTheme");
      const wordStatEl = document.getElementById("wordStat");
      const progressFill = document.getElementById("progressFill");

      function updateWordStat() {{
        const words = isShort ? CFG.shortWords : CFG.fullWords;
        const mins = (words / CFG.wpm).toFixed(1);
        wordStatEl.textContent = words + " 词 · ~" + mins + " min";
      }}

      function formatTime(value) {{
        const m = String(Math.floor(value / 60)).padStart(2, "0");
        const s = String(value % 60).padStart(2, "0");
        return m + ":" + s;
      }}

      function renderTime() {{
        const runningMs = startedAt === null ? 0 : performance.now() - startedAt;
        const seconds = Math.floor((elapsedMs + runningMs) / 1000);
        const warnAt = isShort ? CFG.shortWarnSec : CFG.fullWarnSec;
        const limitAt = isShort ? CFG.shortLimitSec : CFG.fullLimitSec;
        const remaining = limitAt - seconds;
        timerEl.textContent = formatTime(seconds);
        budgetEl.textContent = (remaining < 0 ? "超时 " : "剩余 ") + formatTime(Math.abs(remaining));
        timerEl.classList.toggle("red", remaining <= 0);
        timerEl.classList.toggle("amber", remaining > 0 && seconds >= warnAt);
      }}

      function toggleTimer() {{
        if (startedAt !== null) {{
          elapsedMs += performance.now() - startedAt;
          startedAt = null;
          clearInterval(timerId);
          timerId = null;
          toggleTimerBtn.textContent = "继续计时";
        }} else {{
          startedAt = performance.now();
          // The interval only refreshes the display. Delayed ticks do not lose time.
          timerId = setInterval(renderTime, 200);
          toggleTimerBtn.textContent = "暂停";
        }}
        renderTime();
      }}

      function resetTimer() {{
        clearInterval(timerId);
        timerId = null;
        startedAt = null;
        elapsedMs = 0;
        toggleTimerBtn.textContent = "开始计时";
        renderTime();
      }}

      document.addEventListener("visibilitychange", renderTime);
      const bar = document.querySelector(".topbar");
      if ("ResizeObserver" in window) {{
        new ResizeObserver(function () {{
          document.documentElement.style.setProperty("--bar-height", bar.offsetHeight + "px");
        }}).observe(bar);
      }}

      function toggleMode() {{
        isShort = !isShort;
        document.body.classList.toggle("mode-short", isShort);
        toggleModeBtn.classList.toggle("active-toggle", isShort);
        toggleModeBtn.textContent = isShort ? CFG.shortLabel : CFG.fullLabel;
        renderTime();
        updateWordStat();
      }}

      toggleTimerBtn.addEventListener("click", toggleTimer);
      resetTimerBtn.addEventListener("click", resetTimer);
      toggleModeBtn.addEventListener("click", toggleMode);

      toggleZhBtn.addEventListener("click", function () {{
        hideZh = !hideZh;
        document.body.classList.toggle("hide-zh", hideZh);
        toggleZhBtn.classList.toggle("active-toggle", hideZh);
        toggleZhBtn.textContent = hideZh ? "纯英文脱稿" : "显示中文";
      }});

      toggleQaQuizBtn.addEventListener("click", function () {{
        qaQuiz = !qaQuiz;
        document.body.classList.toggle("qa-quiz", qaQuiz);
        toggleQaQuizBtn.classList.toggle("active-toggle", qaQuiz);
        document.querySelectorAll(".qa-item").forEach(function (el) {{
          el.classList.remove("revealed");
        }});
      }});

      document.querySelectorAll(".qa-reveal-btn").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          const item = btn.closest(".qa-item");
          if (item) item.classList.add("revealed");
        }});
      }});

      document.getElementById("fontDown").addEventListener("click", function () {{
        fontSize = Math.max(13, fontSize - 1);
        document.documentElement.style.setProperty("--script-size", fontSize + "px");
      }});
      document.getElementById("fontUp").addEventListener("click", function () {{
        fontSize = Math.min(22, fontSize + 1);
        document.documentElement.style.setProperty("--script-size", fontSize + "px");
      }});

      toggleThemeBtn.addEventListener("click", function () {{
        const dark = document.body.classList.toggle("dark");
        toggleThemeBtn.classList.toggle("active-toggle", dark);
        toggleThemeBtn.textContent = dark ? "☀️ 亮色" : "🌙 护眼";
      }});

      // Web Speech API read-along & single-word pronunciation
      const synth = window.speechSynthesis || null;
      function stopSpeech() {{
        if (synth) synth.cancel();
        if (activeSpeakBtn) {{
          activeSpeakBtn.classList.remove("speaking");
          activeSpeakBtn = null;
        }}
      }}
      function speakText(text, rate, btn) {{
        if (!synth) return;
        const wasSame = activeSpeakBtn === btn;
        stopSpeech();
        if (wasSame) return;
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = "en-US";
        utter.rate = rate;
        const voices = synth.getVoices ? synth.getVoices() : [];
        const enVoice = voices.find(function (v) {{ return /^en[-_](US|GB)/i.test(v.lang); }});
        if (enVoice) utter.voice = enVoice;
        if (btn) {{
          activeSpeakBtn = btn;
          btn.classList.add("speaking");
          utter.onend = stopSpeech;
          utter.onerror = stopSpeech;
        }}
        synth.speak(utter);
      }}

      if (!synth) {{
        document.querySelectorAll(".speak-btn, .word-speak").forEach(function (b) {{
          b.style.display = "none";
        }});
      }} else {{
        document.querySelectorAll(".speak-btn").forEach(function (btn) {{
          btn.addEventListener("click", function () {{
            const card = btn.closest(".slide-card");
            if (!card) return;
            const text = isShort ? card.dataset.speechShort : card.dataset.speechFull;
            const rate = parseFloat(btn.dataset.rate || "1.0");
            speakText(text, rate, btn);
          }});
        }});
        document.querySelectorAll(".word-speak").forEach(function (btn) {{
          btn.addEventListener("click", function () {{
            speakText(btn.dataset.word || "", 0.88, btn);
          }});
        }});
      }}

      // Reading progress & scroll-spy
      const pills = Array.from(document.querySelectorAll(".nav-pill"));
      function setActivePill(id) {{
        pills.forEach(function (p) {{
          p.classList.toggle("current", p.dataset.target === id);
        }});
      }}
      window.addEventListener("scroll", function () {{
        const docH = document.documentElement.scrollHeight - window.innerHeight;
        const pct = docH > 0 ? Math.min(100, Math.max(0, (window.scrollY / docH) * 100)) : 0;
        progressFill.style.width = pct.toFixed(1) + "%";
      }}, {{ passive: true }});

      if ("IntersectionObserver" in window) {{
        const obs = new IntersectionObserver(function (entries) {{
          entries.forEach(function (entry) {{
            if (entry.isIntersecting) {{
              setActivePill(entry.target.dataset.section);
            }}
          }});
        }}, {{ rootMargin: "-25% 0px -65% 0px" }});
        document.querySelectorAll("[data-section]").forEach(function (sec) {{
          obs.observe(sec);
        }});
      }}

      // Keyboard shortcuts
      document.addEventListener("keydown", function (e) {{
        if (e.repeat || e.isComposing || e.metaKey || e.ctrlKey || e.altKey) return;
        const tag = (e.target && e.target.tagName) ? e.target.tagName.toUpperCase() : "";
        if (tag === "INPUT" || tag === "TEXTAREA") return;
        if (e.code === "Space" && tag !== "BUTTON" && tag !== "A") {{
          e.preventDefault();
          toggleTimer();
        }} else if (e.key === "r" || e.key === "R") {{
          resetTimer();
        }} else if (e.key === "m" || e.key === "M") {{
          toggleMode();
        }} else if (e.key === "q" || e.key === "Q") {{
          const qa = document.getElementById("qa");
          if (qa) qa.scrollIntoView();
        }} else if (/^[1-9]$/.test(e.key)) {{
          const target = document.getElementById("s" + e.key);
          if (target) target.scrollIntoView();
        }}
      }});

      renderTime();
      updateWordStat();
    }})();
  </script>
</body>
</html>
"""


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build an offline HTML presentation rehearsal studio.")
    parser.add_argument("input", help="Path to the structured Markdown speech script.")
    parser.add_argument("-o", "--output", required=True, help="Output HTML file path.")
    parser.add_argument("--title", default=None, help="Optional HTML title override.")
    parser.add_argument("--full-min", type=float, default=5.0, help="Target minutes in full mode (default: 5).")
    parser.add_argument("--short-min", type=float, default=3.0, help="Target minutes in short mode (default: 3).")
    parser.add_argument("--wpm", type=int, default=135, help="Estimated speaking words per minute (default: 135).")
    args = parser.parse_args(argv)

    in_path = pathlib.Path(args.input)
    if not in_path.is_file():
        print(f"Error: input file not found: {in_path}", file=sys.stderr)
        return 1

    md_text = in_path.read_text(encoding="utf-8")
    doc = parse_markdown(md_text)
    if not doc.slides:
        print(f"Error: no '### Slide N — ...' sections found in {in_path}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.output)
    if in_path.resolve() == out_path.resolve() or (out_path.exists() and in_path.samefile(out_path)):
        parser.error("input and output must be different files")
    try:
        rendered = build_html(
            doc,
            title=args.title,
            full_min=args.full_min,
            short_min=args.short_min,
            wpm=args.wpm,
        )
    except ValueError as exc:
        parser.error(str(exc))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")

    fw = sum(count_words_for_slide(s)[0] for s in doc.slides)
    sw = sum(count_words_for_slide(s)[1] for s in doc.slides)
    print(f"Generated {out_path} ({len(doc.slides)} slides, {len(doc.qas)} Q&As, {fw} full words / {sw} short words)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
