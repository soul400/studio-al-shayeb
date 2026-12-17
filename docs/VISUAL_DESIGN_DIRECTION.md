# VISUAL_DESIGN_DIRECTION.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Phase:** 0 — Visual Art Direction & Broadcast Design System  
**Identity:** Hybrid Premium Sports Television + Tier-1 Esports Broadcast  
**Primary Language:** Arabic (`dir="rtl"`)  
**Target Resolution:** 1920×1080 (Control Surface & Broadcast Graphics Canvas)

---

## 1. Visual References & Design Philosophy

### 1.1 Reference Benchmarks
1. **beIN SPORTS / UEFA Champions League Studio Graphics:**
   - *Why relevant:* Demonstrates authoritative Arabic broadcast typography, disciplined dark-slate/gold hierarchy, clean lower-thirds with razor-sharp hairlines, and zero visual clutter.
2. **BLAST Premier / ESL Pro League Esports HUDs:**
   - *Why relevant:* Proves how 1v1 and 4-player live feeds, real-time score deltas, and breaking-news tickers coexist on a 1920×1080 canvas without obscuring video action.
3. **Ross Video / Blackmagic ATEM Master Control Surfaces:**
   - *Why relevant:* Establishes unmistakable **Preview (Green)** vs. **Program / On-Air (Red)** tally semantics so an operator never confuses what is queued with what is live.

### 1.2 Anti-Patterns (Strictly Forbidden)
- **No SaaS Dashboard Cards:** No rounded-2xl floating cards with heavy drop shadows or excessive padding.
- **No Neon/Cyberpunk Gradients:** No glowing borders, purple/cyan gradients, or glassmorphism blur over live video controls.
- **No Oversized Decorative Icons:** Icons are 14px–18px utilitarian broadcast glyphs only.
- **No Unbounded Scrolling Pages:** The primary MCR (Master Control Room) workspace fits cleanly within a `1920×1080` viewport (`100vh`) with structured, dense panels separated by `1px` structural rules.

---

## 2. Design Tokens

### 2.1 Color System (Charcoal Black, Refined Gold, Crisp White)

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#0B0D10` | Deep studio charcoal background (primary canvas) |
| `--bg-surface` | `#13161B` | Panel & module container background |
| `--bg-elevated` | `#1B1F26` | Interactive buttons, active table rows, fader tracks |
| `--border-hairline` | `#262B35` | `1px` structural grid dividers |
| `--gold-primary` | `#C9A24D` | Brand accent, active tab underline, A1 League badges, broadcast rules |
| `--gold-highlight` | `#E2C275` | Hover states, key rank #1–#3 emphasis |
| `--gold-muted` | `#8F702E` | Subtle metallic borders on on-air graphics |
| `--text-primary` | `#F5F6F8` | Primary Arabic labels, creator names, active values |
| `--text-secondary` | `#9CA3AF` | Metadata, timestamps, secondary headers |
| `--text-muted` | `#6B7280` | Disabled states, grid ticks |

### 2.2 Broadcast Tally & Data Freshness Semantics
*Reserved exclusively for operational state—never used as decoration:*

| Token | Hex | Meaning |
| :--- | :--- | :--- |
| `--tally-program` | `#D92D20` | **ON AIR / PROGRAM (على الهواء)** — Live output border, active scene tally, Emergency button |
| `--tally-preview` | `#12B76A` | **PREVIEW / READY (معاينة)** — Queued scene border, healthy stream indicator (`LIVE`) |
| `--status-stale` | `#F79009` | **STALE / WARNING (بيانات قديمة)** — Outdated ranking snapshot, buffering stream |
| `--status-offline` | `#4B5563` | **OFFLINE (غير متصل)** — Disconnected source or API |

---

## 3. Typography System

### 3.1 Font Stack
- **Arabic UI & Broadcast Display:** `IBM Plex Sans Arabic` (Primary) with `Cairo` fallback.
  - *Rationale:* Clean geometric-kufic proportions, exceptional legibility at small broadcast sizes (13px–16px) and bold lower-thirds (28px–42px), balanced diacritic/baseline alignment.
- **Numerals, Clocks, dB Meters & Rank Deltas:** `IBM Plex Mono` / `JetBrains Mono` with mandatory `font-variant-numeric: tabular-nums`.
  - *Rationale:* Prevents horizontal jitter when live clocks, scores, or audio meters update every second.

### 3.2 Type Scale (1920×1080 Control Surface)

| Role | Font / Weight | Size / Line-Height | Usage |
| :--- | :--- | :--- | :--- |
| **Broadcast Title** | IBM Plex Sans Arabic / 700 | `20px / 28px` | Studio header (`ستديو الشايب`) & match titles |
| **Panel Header** | IBM Plex Sans Arabic / 600 | `13px / 18px` | Section headers (uppercase/tracked feel) |
| **Data Table / Control** | IBM Plex Sans Arabic / 500 | `14px / 20px` | Creator names, scene buttons, notes |
| **Micro Metadata** | IBM Plex Sans Arabic / 400 | `12px / 16px` | Freshness timestamps, source health |
| **Numeric Telemetry** | IBM Plex Mono / 600 | `14px–18px` | Studio clock, rank `#01`, `+14,200`, `-6.0 dB` |

---

## 4. Arabic RTL Behavior & Engineering Exceptions

The entire application uses `dir="rtl"` and logical CSS properties (`margin-inline-start`, `padding-inline-end`, `border-inline-start`).

**Mandatory LTR Exceptions (`dir="ltr"` + `unicode-bidi: isolate`):**
1. **Broadcast Clocks & Timers:** `00:42:18`, `14:00:00 AST`.
2. **Audio dB Values & Scores:** `-12.5 dB`, `+125,400`.
3. **Creator Handles & URLs:** `@username`, `127.0.0.1:8765`.
4. **Horizontal Audio Meters:** Left-to-right peak meter fill (`-60 dB` → `0 dB`).

---

## 5. Control Surface Layout Rules (1920×1080)

```
+---------------------------------------------------------------------------------------------------+
| TOP TELEMETRY BAR (48px): [LOGO ستديو الشايب] | OBS: متصل | DATA: LIVE 14:00 | CLOCK | [طوارئ]    |
+-----------------------------------------------+---------------------------------------------------+
|                                               |                                                   |
|  PREVIEW & PROGRAM MONITORS (Top-Right RTL)   |   MULTI-LIVE ARENA (4-UP GRID)                    |
|  [معاينة PREVIEW]      [على الهواء PROGRAM]    |   [SLOT 1 + AUDIO]   [SLOT 2 + AUDIO]             |
|  (Green 2px Tally)     (Red 2px Tally)        |   [SLOT 3 + AUDIO]   [SLOT 4 + AUDIO]             |
|  [TRANSITION / CUT]                           |                                                   |
|                                               +---------------------------------------------------+
|  SCENE & GRAPHICS DECK                        |   INTELLIGENCE DOCK (Tabbed / Split)              |
|  [Scenes: 4-Up | 1v1 | Focus | Leaderboard]   |   - Ranking Center (MENA Hourly | A1 League)      |
|  [Graphics: Lower 3rd | Ticker | Scoreboard]  |   - Match Analysis & Notes                        |
|                                               |   - AI Analyst Alerts & Talking Points            |
+-----------------------------------------------+---------------------------------------------------+
```

- **Grid Discipline:** `1px solid #262B35` borders between zones; `8px` (`0.5rem`) base spacing unit; `2px` sharp corner radius (`rounded-sm`)—never `16px` pill-shaped cards.
- **Tally Clarity:** `PROGRAM` monitor and active `PROGRAM` scene button always carry a `2px solid #D92D20` border and a crisp `على الهواء` badge. `PREVIEW` carries `2px solid #12B76A`.

---

## 6. Broadcast Graphics Specifications (1920×1080 On-Air Overlays)

All OBS Browser Source overlays obey **Television Safe Areas**:
- **Action Safe (93%):** `67px` horizontal / `38px` vertical margin.
- **Title Safe (90%):** `96px` horizontal / `54px` vertical margin.

### 6.1 Core Graphic Components
1. **Lower Third (الشريط السفلي):**
   - Positioned bottom-right (RTL anchor) inside Title Safe (`right: 96px; bottom: 72px`).
   - Charcoal `#0B0D10` (94% opacity) backing, `3px` vertical Refined Gold `#C9A24D` accent bar on the right edge, crisp white Arabic name + gold league/rank pill.
   - Animation: `280ms cubic-bezier(0.16, 1, 0.3, 1)` horizontal slide-in from right edge.
2. **Leaderboard Slate (جدول الترتيب):**
   - Centered or right-docked 10-row broadcast table with alternating `#0B0D10` / `#13161B` rows, gold `#1`–`#3` rank badges, green/red rank delta arrows (`▲` / `▼`), and a mandatory **Data Timestamp Footer**.
3. **Match Scoreboard (لوحة المواجهة):**
   - Top-center compact pill (`width: 680px; top: 42px`) showing Competitor A (Gold) vs. Competitor B (White/Charcoal), live rank/score, and match timer.
4. **Breaking News Ticker (شريط الأخبار العاجلة):**
   - Full-width `40px` bottom bar (`bottom: 0` or `bottom: 24px` inside Action Safe) with a gold `عاجل | ستديو الشايب` anchor block on the right and smooth RTL scrolling headlines.
5. **Countdown Graphic (العد التنازلي):**
   - Fullscreen charcoal slate with subtle geometric gold hairline frame, large tabular countdown clock, and "يبدأ البث قريباً" / hourly-reset label.
