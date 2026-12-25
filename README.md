<div align="center">

# PreCoach — 演讲分屏排练工作台 & Agent Skill

**Turn any Markdown speech script into an offline, split-screen presentation rehearsal studio — with live pacing stopwatch, 5/3-min trim toggle, Web Speech pronunciation audio, and Q&A self-quiz mode.**

[下载 v1.0.0 工具包](https://github.com/Zou-Zhongyuan/preCoach/releases/download/v1.0.0/preCoach-v1.0.0.zip) · [离线排练示例](https://github.com/Zou-Zhongyuan/preCoach/releases/download/v1.0.0/preCoach-v1.0.0-demo.html) · [在线交互演示 (GitHub Pages)](https://zou-zhongyuan.github.io/preCoach/) · [实时体验 Demo 页](https://zou-zhongyuan.github.io/preCoach/demo.html) · [工程技术博客](docs/blog-post.md)

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-16a34a)
![CI](https://github.com/Zou-Zhongyuan/preCoach/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/License-MIT-blue)

</div>

<p align="center">
  <a href="https://zou-zhongyuan.github.io/preCoach/film/">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="./docs/film/poster.jpg">
      <img src="./docs/film/preview.webp" alt="preCoach · 演讲突然缩短两分钟，按 M 切稿，再练一次答辩。 点击观看有声版。" width="800">
    </picture>
  </a>
  <br>
  <a href="https://zou-zhongyuan.github.io/preCoach/film/"><strong>▶ 播放 preCoach 宣传片 · 00:24</strong></a> &nbsp;·&nbsp; <a href="https://zou-zhongyuan.github.io/preCoach/film/precoach.mp4">高清 MP4</a>
</p>

---

## 为什么做 PreCoach？

准备全英文技术演示或课程答辩时，传统排练方式通常有两个痛点：
- **直接在 Word / Markdown 里背稿**：没有计时器、没法一键隐藏“超时可删句”、也没有 Q&A 遮罩自测和生词发音提示。
- **使用 PPT 演讲者视图（Presenter View）**：排练时往往占用全屏，很难在单块笔记本屏幕上“左看幻灯片、右跟互动式手卡”并随时调整中英对照和字号。

**PreCoach** 用零外部依赖的 Python 脚本把标准 Markdown 演讲稿编译为**单文件离线 HTML 排练工作台**，并封装为可复用的 **Agent Skill**，配合桌面分屏工具（如 macOS 台前调度自动成组 + 窗口对齐）即可 10 秒搭好“左 Slide + 右提词器”的实战排练环境。

## 功能对比

| 能力项 | 纯 Markdown / 文档 | PPT 演讲者视图 | PreCoach |
| :--- | :---: | :---: | :---: |
| 窄屏分屏友好（~600px 右半屏即可） | 一般 | 占满双屏/全屏 | **原生适配窄屏** |
| 动态正计时 + 90%/100% 变色预警 | 无 | 固定计时 | **支持（随 5/3 分钟模式自动切换阈值）** |
| 一键切换「完整版 / 精简版」并重算词数 | 无 | 无 | **支持（自动隐藏 `[可略]` 句段）** |
| 一键隐藏中文进入「纯英文脱稿」 | 无 | 无 | **支持** |
| 离线英文跟读与生词点读 (`🔊`) | 无 | 无 | **支持（浏览器 `speechSynthesis`）** |
| Q&A 遮罩自测模式 | 无 | 无 | **支持（点击逐题揭晓参考回答）** |
| 外部依赖 / 安装体积 | 视编辑器而定 | Office 套件 | **零依赖，单 HTML 文件离线打开** |

## 核心快捷键与工具栏

- **计时器**：`Space` 开始/暂停计时，`R` 一键重置；同时显示已用时间和剩余时间，达到目标的 90% 变橙，超时后显示超出时长。切换模式会按新目标重新计算，切到后台再回来也会补上经过的时间。
- **模式切换**：`M` 一键在**完整版**与**精简版**之间切换，顶部实时更新本模式总词数与预估分钟数。
- **快速跳转**：`1`–`9` 跳到对应 Slide，`Q` 直达 Q&A，滚动时顶部导航胶囊自动高亮当前位置（Scroll-Spy）。
- **语音跟读**：每页提供 `🔊 0.85x`（慢速纠音）与 `🔊 1.0x`（常速模拟），词汇卡支持单词点读。
- **护眼阅读**：支持 `A-` / `A+` 字号调节与亮色/暗色主题切换。

## 架构概览

```mermaid
flowchart LR
    MD["结构化演讲稿 (.md)<br/>Slides · [可略] · 指图动作 · 速记卡 · Q&A"] --> CLI["scripts/build_rehearsal.py<br/>(零依赖 Python 标准库)"]
    CLI --> HTML["离线单文件排练工作台 (.html)<br/>秒表 · 语音朗读 · Q&A自测 · 暗色模式"]
    HTML --> SPLIT["桌面左右分屏练习<br/>左侧幻灯片 (.pptx/.pdf) + 右侧 PreCoach"]
    SKILL["SKILL.md<br/>Agent Skill 自动化封装"] -.-> CLI
```

## 快速开始

### 1. 命令行直接使用（无需安装任何第三方库）

```bash
git clone https://github.com/Zou-Zhongyuan/preCoach.git
cd preCoach

python3 scripts/build_rehearsal.py examples/sample_pitch.md -o build/rehearsal.html \
  --title "SolarGrid Pitch Rehearsal" --full-min 5 --short-min 3

open build/rehearsal.html
```

### 2. 安装为 Agent Skill

将本仓库中的 `SKILL.md` 与 `scripts/build_rehearsal.py` 放入你的 Agent Skills 目录（例如 `~/.gemini/config/skills/presentation-rehearsal/` 或项目级 `.agents/skills/presentation-rehearsal/`），之后在对话中直接要求 AI：
- “把我的演讲稿转成排练工作台，并帮我左右分屏打开 PPT 和练习页”

### 3. 分享给朋友 / 队友的 AI 一键安装指令

直接把下面这段话发给对方的 AI 编程助手（Antigravity / Claude Code / Codex / Cursor）：

> 请帮我从 `https://github.com/Zou-Zhongyuan/preCoach.git` 安装 `presentation-rehearsal` Skill 到本机 Skills 目录（例如 `~/.gemini/config/skills/presentation-rehearsal/` 或 `~/.agents/skills/presentation-rehearsal/`），运行 `python3 -m unittest discover -s tests -v` 确认可用后告诉我。以后我给你演讲稿或 PPT 时，直接用它生成带计时器、语音跟读和 Q&A 自测的练习页面。

### 4. 运行单元测试

```bash
python3 -m unittest discover -s tests -v
```

## 相关链接

- **在线互动展示与技术博客**：[https://zou-zhongyuan.github.io/preCoach/](https://zou-zhongyuan.github.io/preCoach/)
- **直接体验在线生成的排练 Demo**：[https://zou-zhongyuan.github.io/preCoach/demo.html](https://zou-zhongyuan.github.io/preCoach/demo.html)
- **可复制转载的中文技术博客全文**：[docs/blog-post.md](docs/blog-post.md)

## License

MIT © 2026 [Zhongyuan Zou](https://github.com/Zou-Zhongyuan)
