# SolarGrid — Microgrid Energy Scheduler Pitch

- **Presenter**：Alex Chen
- **Format**：4 Slides · 5-Minute Full / 3-Minute Short Demo
- **Stack**：Zero-Dependency Edge Controller + Time-Series Forecast

---

## 二、逐页中英对照演讲稿

### Slide 1 — SolarGrid（概念与痛点）
> **目标时长**：`0:00 – 0:45`
> **本页关键词**：`peak shaving` · `offline resilience` · `fixed campus grid`

**[台风 / 指图动作]**
- Point to the rooftop solar icon and the battery bar on the left side of the slide.

**English Script:**
> Hello everyone. I'm Alex, and today I'm presenting **SolarGrid**, a local energy scheduler designed to cut peak electricity bills for multi-building sites.
>
> Instead of streaming sensor data to a remote cloud server, SolarGrid runs an **offline forecast loop** directly on an edge gateway. `[可略]` That keeps control latency predictable even when external internet links drop during storms.

**中文大意对照：**
> 大家好，我是 Alex，今天展示 **SolarGrid**——一款面向多楼宇园区的本地能源调度器，用于削减用电高峰账单。
> 它不依赖远程云端流式计算，而是直接在边缘网关上运行离线预测闭环。`[可略]` 这样即使暴雨天外网中断，控制延迟依然稳定可控。

### Slide 2 — How Scheduling Works（核心调度规则）
> **目标时长**：`0:45 – 1:40`
> **本页关键词**：`price threshold` · `battery buffer` · `override safety`

**[台风 / 指图动作]**
- Trace the three-step loop: Forecast load → Compare tariff → Dispatch battery.

**English Script:**
> Every five minutes, the scheduler compares predicted demand against the utility price curve. When demand crosses the **tariff threshold**, stored battery power discharges locally to shave the peak.
>
> `[可略]` Crucially, a hard reserve floor keeps twenty percent battery capacity untouched for emergency lighting and life-safety loads.

**中文大意对照：**
> 调度器每五分钟将预测负荷与电价曲线对比一次；一旦突破电价阈值，就地释放储能电池来削峰。
> `[可略]` 同时系统设有硬性保底线，始终保留 20% 电量专供应急照明等关键负载。

### Slide 3 — Peak-Hour Trade-off（削峰权衡案例）
> **目标时长**：`1:40 – 2:35`
> **本页关键词**：`2 PM surge` · `pre-charge` · `cost vs wear`

**[台风 / 指图动作]**
- Point to the 14:00 afternoon spike on the chart and compare the two dashed curves.

**English Script:**
> Look at the **2 PM cooling surge**: charging blindly right before noon looks cheaper per cycle, yet leaves the battery half-empty by two o'clock.
>
> Pre-charging slightly higher during the morning solar window avoids that afternoon penalty and cuts daily peak charges by **eighteen percent**. `[可略]` We also cap charge cycles per day so short-term savings never accelerate battery wear.

**中文大意对照：**
> 看下午两点的制冷峰值：中午临近才匆忙充电看似单次成本低，到两点时电量却会捉襟见肘。
> 在上午光伏窗口提前蓄能，就能避开午后高价惩罚，使日峰值电费降低 18%。`[可略]` 我们还限制了每日充放循环次数，避免为了短期省钱加速电池衰减。

### Slide 4 — Prototype Results & Next Steps（原型数据与计划）
> **目标时长**：`2:35 – 3:15`
> **本页关键词**：`30-day replay` · `18% peak cut` · `field pilot`

**[台风 / 指图动作]**
- Point to the 30-day replay metrics, then look up to the audience for the closing line.

**English Script:**
> Across a thirty-day historical replay, SolarGrid reduced peak demand charges by **eighteen percent** with zero reserve violations.
>
> `[可略]` Next, we will run a two-week hardware-in-the-loop pilot with real inverter telemetry. Thank you for listening, and I welcome your questions.

**中文大意对照：**
> 在 30 天历史数据回放测试中，SolarGrid 将峰值电费降低了 18%，且零次触发安全电量越界。
> `[可略]` 下一步我们将接入真实逆变器遥测开展两周的半实物试点。感谢聆听，欢迎提问。

---

## 三、上台一页速记卡

| 页码 | 指图动作 | 核心理由（1 句话） |
| :--- | :--- | :--- |
| **S1** | 指光伏与储能条 | 边缘离线闭环，断网也能稳控延迟 |
| **S2** | 划过 3 步流程 | 低于 20% 硬性保底，安全优先于省钱 |
| **S3** | 指 14:00 峰值曲线 | 上午提前蓄能避免午后高价，同时限循环防衰减 |
| **S4** | 指 30 天回放柱状图 | 18% 降峰 + 零越界，准备接入真实逆变器试点 |

---

## 四、易卡壳英文词发音提示

- **microgrid** `/ˈmaɪkroʊɡrɪd/`（MY-kro-grid，微电网）
- **tariff** `/ˈtærɪf/`（TA-rif，电价费率/关税）
- **threshold** `/ˈθreʃhoʊld/`（THRESH-hold，阈值）
- **telemetry** `/təˈlemətri/`（tuh-LEM-uh-tree，遥测数据）
- **prototype** `/ˈproʊtətaɪp/`（PRO-tuh-type，原型）
- **resilience** `/rɪˈzɪliəns/`（ri-ZIL-yuhns，韧性/抗中断能力）

---

## 五、高频提问 Q&A

### Q1: Why run the scheduler on a local gateway instead of the cloud?
- **English Answer:**
  > "Local execution eliminates cloud round-trip latency and guarantees uninterrupted peak shaving even if external network connectivity fails."
- **中文要点**：本地执行消除云端往返延迟，并在断网时仍保证削峰不中断。

### Q2: How do you prevent battery degradation from frequent cycling?
- **English Answer:**
  > "We enforce both a twenty-percent state-of-charge floor and a daily cycle cap inside the objective function, trading tiny marginal savings for long-term cell health."
- **中文要点**：在优化目标里同时约束 20% 电量下限与每日循环上限，保护电池寿命。

### Q3: What happens if cloud cover suddenly drops solar output?
- **English Answer:**
  > "The five-minute rolling horizon re-solves from live meter readings, smoothly shifting the shortfall to grid power without violating reserve limits."
- **中文要点**：每 5 分钟滚动重算一次，遇阴天云遮时平滑切换市电兜底。

### Q4: What is your immediate next milestone after simulation replay?
- **English Answer:**
  > "Running a two-week hardware-in-the-loop pilot to validate Modbus inverter response times under real thermal loads."
- **中文要点**：开展两周半实物试点，验证真实 Modbus 逆变器响应延迟。
