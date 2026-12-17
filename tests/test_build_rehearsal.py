import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import build_rehearsal  # noqa: E402


SAMPLE_MD = """# Demo Pitch Script

- **Speaker**：Alex Chen
- **Slides**：2

---

## Slides

### Slide 1 — Hook & Concept
> **目标时长**：`0:00 – 0:45`
> **本页关键词**：`microgrid` · `solar`

**[台风 / 指图动作]**
- Point to the campus grid diagram.

**English Script:**
> Hello everyone. Today I present **SolarGrid**, a lightweight scheduler.
>
> `[可略]` It balances battery storage across three buildings.

**中文大意对照：**
> 大家好，今天我展示 SolarGrid 调度器。
> `[可略]` 它可以在三栋楼之间平衡储能。

### Slide 2 — Results <script>alert(1)</script>
> **Duration**：`0:45 – 1:30`
> **Keywords**：`latency`

**[Gesture]**
- Highlight the chart.

**English Script:**
> Our prototype cuts peak load by twenty percent. `[可略]` Future tests will cover rainy weeks.

**中文大意对照：**
> 原型降低了 20% 峰值负载。`[可略]` 未来测试将覆盖阴雨周。

## 速记卡

| 页码 | 动作 | 核心理由 |
| :--- | :--- | :--- |
| **S1** | 指电网图 | 说明核心价值 |

## 发音

- **prototype** `/ˈproʊtətaɪp/`（PRO-tuh-type）

## Q&A

### Q1: Why not use cloud control?
- **English Answer:**
  > "Local scheduling keeps latency under ten milliseconds even offline."
- **中文要点**：本地调度保证离线低延迟。
"""


class TestBuildRehearsal(unittest.TestCase):
    def test_parse_and_word_counts(self) -> None:
        doc = build_rehearsal.parse_markdown(SAMPLE_MD)
        self.assertEqual(doc.heading, "Demo Pitch Script")
        self.assertEqual(len(doc.slides), 2)
        self.assertEqual(doc.slides[0].duration, "0:00 – 0:45")
        self.assertEqual(len(doc.cue_rows), 1)
        self.assertEqual(len(doc.vocab), 1)
        self.assertEqual(len(doc.qas), 1)

        fw1, sw1 = build_rehearsal.count_words_for_slide(doc.slides[0])
        self.assertEqual(sw1, 9)
        self.assertEqual(fw1, 16)

        fw2, sw2 = build_rehearsal.count_words_for_slide(doc.slides[1])
        self.assertEqual(sw2, 8)
        self.assertEqual(fw2, 14)

    def test_html_generation_features_and_escaping(self) -> None:
        doc = build_rehearsal.parse_markdown(SAMPLE_MD)
        rendered = build_rehearsal.build_html(doc, title="Sample Rehearsal")
        self.assertIn("<title>Sample Rehearsal</title>", rendered)
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertIn("speechSynthesis", rendered)
        self.assertIn("qa-quiz", rendered)
        self.assertIn("toggleTheme", rendered)
        self.assertIn('class="optional"', rendered)

    def test_invalid_time_and_pace_are_rejected(self) -> None:
        doc = build_rehearsal.parse_markdown(SAMPLE_MD)
        for option in ({"full_min": float("nan")}, {"short_min": float("inf")},
                       {"short_min": -1}, {"full_min": 0.001}, {"wpm": 0}):
            with self.subTest(option=option), self.assertRaises(ValueError):
                build_rehearsal.build_html(doc, **option)

    def test_input_cannot_be_replaced_by_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp) / "script.md"
            source.write_text(SAMPLE_MD, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, build_rehearsal.__file__, str(source), "-o", str(source)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("different files", proc.stderr)
            self.assertEqual(source.read_text(encoding="utf-8"), SAMPLE_MD)

    def test_cli_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = pathlib.Path(tmp)
            md_path = tmp_dir / "pitch.md"
            html_path = tmp_dir / "out.html"
            md_path.write_text(SAMPLE_MD, encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "build_rehearsal.py"), str(md_path), "-o", str(html_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue(html_path.is_file())
            self.assertIn("2 slides, 1 Q&As", proc.stdout)


if __name__ == "__main__":
    unittest.main()
