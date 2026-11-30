# 从一次上台排练到开源 Agent Skill：我做了一个零依赖双屏提词工作台 PreCoach

> **项目仓库**：[https://github.com/Zou-Zhongyuan/preCoach](https://github.com/Zou-Zhongyuan/preCoach)  
> **在线交互演示**：[https://zou-zhongyuan.github.io/preCoach/](https://zou-zhongyuan.github.io/preCoach/)（直接体验 Demo：[demo.html](https://zou-zhongyuan.github.io/preCoach/demo.html)）

准备英文课程汇报或项目 Pitch 时，很多同学都有过同样的经历：幻灯片和演讲稿都写好了，但一到真要开口排练就手忙脚乱——文档软件没有计时器，看不出讲到超时几秒；遇到现场临时限缩时间也不知道删哪几句；想脱离中文逐字稿脱稿练习时，屏幕上一堆翻译又总忍不住去瞄；到了 Q&A 环节，看着参考答案总觉得“我都懂”，真被老师点名一问却当场卡壳。

于是我把这次实战排练的工作流抽离出来，做成了 **PreCoach**：一个零依赖 Python 命令行工具 + 单文件离线 HTML 排练工作台，并封装成了一个可复用的 **Agent Skill**（`presentation-rehearsal`）。

---

## 一、核心设计思路：把演讲稿当成“交互界面”而不只是文档

在构思 PreCoach 时，我尽量克制技术栈膨胀：不引 React、不用打包器、不调用任何需要付费或联网的语音 API。最终产物只有一个不到 20KB 的静态 HTML，浏览器打开即可离线使用。

围绕“左屏放 Slide、右屏放提词器”的笔记本窄屏场景，我重点做了五个功能：

1. **随模式自适应的秒表预警**  
   顶部固定条常驻计时器（快捷键 `Space` 启动/暂停，`R` 重置）。它不是死板的秒表，而是会读取你当前的时长模式：在 **5 分钟模式** 下到 `4:30` 变橙色、`5:00` 变红色；切换到 **3 分钟精简模式**（快捷键 `M`）后，自动将阈值切到 `2:45` 与 `3:00`，同时重新统计删去 `[可略]` 句段后的实际英文词数。
2. **中英双语切换与 `[可略]` 弹性裁剪**  
   讲稿里那些“锦上添花但不影响主逻辑”的拓展句，只要在 Markdown 里标上 `` `[可略]` ``，点一下顶部按钮就能整段平滑隐藏；熟练两遍后点一下「纯英文脱稿」，所有中文对照即刻隐去，只留关键词与指图动作提示。
3. **浏览器原生英文跟读与难词点读（`🔊`）**  
   利用浏览器内置的 `window.speechSynthesis`，每张 Slide 卡片右上角都配有 `🔊 0.85x`（慢速纠音）与 `🔊 1.0x`（常速模拟），发音词汇区每个单词也都有独立点读按钮，在精简模式下朗读会自动跳过被折叠的 `[可略]` 内容。
4. **Q&A 自测遮罩模式**  
   点击顶部的「Q&A 自测」，所有提问的英文回答与中文要点都会暂时隐藏，只保留问题本身和「点击揭晓回答」按钮。先自己口述一遍，再点开对照，练习效率高很多。
5. **Scroll-Spy 导航与护眼阅读体验**  
   支持数字键 `1`–`9` 秒跳对应 Slide、`Q` 跳到答辩库，滚动时导航胶囊自动高亮当前页，并提供 `A-`/`A+` 字号调节与暗色护眼主题。

---

## 二、桌面自动化踩坑：macOS 台前调度下的左右分屏

为了做到“一句话自动打开 PPT 和提词页并摆好位置”，我顺便整理了结合 `cua-driver` 做 macOS 桌面分屏的经验：

- **Keynote 导入兼容与多路径容错**：部分由脚本生成的 `.pptx` 在 Keynote 中可能报格式无效，此时应优雅退回到 WPS Office / PDF 查看器，再进行窗口布局。
- **台前调度（Stage Manager）分组坑**：如果用户开启了 macOS 台前调度，直接分别对两个窗口调用置顶，后置顶的 App 会把前一个 App 挤回左侧缩略图栏，没法并排对照。实测有效的做法是：**先把主窗口临时右移露出左侧缩略图条，再通过 `Shift + Click` 将另一个窗口合入同一个 Stage 窗口组**，随后即可用 `set_window_frame` 精确铺满左 `0..860` 与右 `860..1470`。

---

## 三、如何快速使用与复用

```bash
git clone https://github.com/Zou-Zhongyuan/preCoach.git
cd preCoach

# 1. 运行单元测试
python3 -m unittest discover -s tests -v

# 2. 编译示例演讲稿为离线练习工作台
python3 scripts/build_rehearsal.py examples/sample_pitch.md -o demo.html --full-min 5 --short-min 3
```

如果你想把它作为 **Agent Skill** 长期使用，只需将仓库中的 `SKILL.md` 和 `scripts/build_rehearsal.py` 放到本地 Skills 目录即可。下次写完任何报告或答辩稿，直接让 AI 调用该 Skill 生成页面并帮你并排摆上桌面，几分钟就能完成一轮高效脱稿彩排。
