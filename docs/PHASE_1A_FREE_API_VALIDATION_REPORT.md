# PHASE_1A_FREE_API_VALIDATION_REPORT.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Validation Date & Time:** 2026-12-08T11:34:09Z (14:34 AST)  
**Scope:** Continuation of Phase 1A only (EulerStream Community & optional TikTool Sandbox free-access validation).  
**Policy Compliance:** Zero paid purchases, zero credit-card trials, zero auth/CAPTCHA bypasses, zero unauthorized streams, zero fabricated data, and zero modifications to prior Phase 0 / Phase 1A reports.

---

## 1. Test Matrix & Empirical Evidence

| Provider & Tier Tested | Exact Endpoint / Event | Auth Requirement | Result | Sanitized Response Fields / Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **EulerStream** (Anonymous IP / No Key) | `GET https://tiktok.eulerstream.com/webcast/rate_limits` & `https://api.eulerstream.com/webcast/rate_limits` | None (IP-based) | **PASS** (`200 OK`) | `code`, `message`, `day.{max, remaining, reset_at}`, `hour.{max, remaining, reset_at}`, `minute.{max, remaining, reset_at}` |
| **EulerStream** (Anonymous / Community) | `GET https://tiktok.eulerstream.com/webcast/rankings` | Paid Business Plan | **BLOCKED** (`401 Unauthorized`) | `code: 401`, `message: "This endpoint requires a Business plan. Purchase one at https://www.eulerstream.com/pricing."` |
| **EulerStream** (Anonymous / Community) | `GET /webcast/leaderboard`, `/tiktok/leaderboards` | N/A | **BLOCKED** (`404 Not Found`) | `code: 404`, `message: "Route '...' DNE"` |
| **EulerStream** (Community WebSocket / `TikTokLive`) | Live room events (`comment`, `gift`, `like`, `share`, `roomUser`) | Free account key (2,500 req/day, 25 WS) or anonymous IP | **NOT TESTED** | No owner-authorized TikTok LIVE stream/account was provided; unauthorized streams were not used. |
| **TikTool** (`api.tik.tools`, Anonymous) | `GET /webcast/rankings`, `GET /webcast/leaderboard` | `x-api-key` (`tk_...`) | **BLOCKED** (`403 Forbidden`) | `status_code: -1`, `required_tier: "sandbox"`, `current_tier: "anon"`, `error: "No API key was received..."` |
| **TikTool** (`api.tik.tools`, Sandbox) | Sandbox account (`tk_...`) | Free signup (7-day trial) | **NOT TESTED** | No Sandbox key supplied; 7-day trial is temporary (not permanent free access) and masks ranks beyond Top 10 per docs. |

---

## 2. Observed Rate Limits (Measured vs. Documented)

- **Measured (Live `200 OK` from `/webcast/rate_limits` at `11:34:09Z`):**
  - Anonymous / Unauthenticated IP quota: **`100` requests/day**, **`30` requests/hour**, **`5` requests/minute**.
- **Documented (EulerStream Community Free Account with API Key):**
  - **`2,500` requests/day**, **`25` concurrent cloud WebSockets** (up to **8 hours** per connection).
- **Documented (TikTool Sandbox):**
  - **7-day temporary evaluation key** only (not permanent free access); masks leaderboards beyond Top 10; unmasked Top 99 requires **Pro** (~\$49/mo) and unmasked League (`A1`–`D5`) requires **Ultra** (~\$149/mo).

---

## 3. Separate Conclusions by Capability

### A. LIVE Room Events (Comments, Gifts, Likes, Shares, Viewer Counts)
- **Status:** **DOCUMENTED FREE / LIVE TEST NOT PERFORMED (NO AUTHORIZED STREAM).**
- EulerStream's Community tier (and `TikTokLive` / `tiktok-live-connector` SDKs) documents support for real-time room events (`comment`, `gift`, `like`, `share`, viewer counts) within 2,500 req/day and 25 concurrent WebSockets.
- **Limitation:** Because no owner-authorized TikTok LIVE stream was provided during Phase 1A, live event reception could not be executed.

### B. MENA Hourly Ranking
- **Status:** **BLOCKED (PAID ACCESS REQUIRED).**
- EulerStream's `/webcast/rankings` returned **`401 Unauthorized`** requiring a paid **Business plan** (`https://www.eulerstream.com/pricing`).
- TikTool's `/webcast/rankings` and `/webcast/leaderboard` returned **`403 Forbidden`** without an API key; permanent unmasked regional leaderboards require a paid **Pro** plan (~\$49/mo).
- In-room `rankUpdate` and `roomUserSeq.topViewers` are **not** substitutes for MENA hourly rankings and were not counted as such.

### C. A1 League Ranking
- **Status:** **BLOCKED (PAID ACCESS REQUIRED).**
- EulerStream does not expose A1 League standings on the Community tier (`/webcast/rankings` is `401` Business-only).
- TikTool's `/webcast/leaderboard/league` (`class=2000` for `A1`) is blocked (`403` without key) and documented as requiring the paid **Ultra** tier (~\$149/mo).

---

## 4. Final Recommendation

1. **Use EulerStream Community (Free Account)** only for **in-room LIVE event telemetry** (comments, gifts, likes, shares) on authorized streams—subject to a live smoke test once an authorized creator stream is available.
2. **Do not rely on free Community/Sandbox tiers for Ranking Center.** Both **MENA Hourly Rankings** and **A1 League Rankings** require paid API subscriptions (TikTools Pro/Ultra or EulerStream Business + Catalog add-ons) unless the project owner opts for manual ranking entry.
3. **Require owner decision** on whether to fund a paid ranking API subscription before authorizing Phase 1B Ranking Center development.

---

**FINAL DECISION GATE:**

`PAID ACCESS REQUIRED FOR CORE RANKING FEATURES`

*(Stopped at Phase 1A Free API Validation gate. Awaiting explicit project-owner approval before any Phase 1B work.)*
