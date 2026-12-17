# PHASE_1A_API_CAPABILITY_MATRIX.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Validation Timestamp:** 2026-12-08T11:08:07Z (14:08 AST)  
**Test Script:** `phase_1a_spike/test_ranking_apis.py` (temporary)  
**Policy:** Zero paid purchases, zero auth/CAPTCHA bypass, zero fabricated payloads.

---

## 1. Live Probe Results (Unauthenticated / Free Access)

| Provider | Endpoint Probed | HTTP Status | Actual Response / Evidence | Free Access? |
| :--- | :--- | :--- | :--- | :--- |
| **TikTools (`api.tik.tools`)** | `GET /webcast/rankings` | `403 Forbidden` | `"No API key was received for /webcast/rankings. Send your key in the x-api-key header... required_tier: sandbox, current_tier: anon"` | **NO** (Requires registered `tk_...` key) |
| **TikTools (`api.tik.tools`)** | `GET /webcast/leaderboard` | `403 Forbidden` | `"No API key was received for /webcast/leaderboard... required_tier: sandbox, current_tier: anon"` | **NO** (Requires registered `tk_...` key) |
| **TikTools (`api.tik.tools`)** | `GET /webcast/ranks`, `/webcast/league` | `404 Not Found` | `"All REST endpoints use the /webcast/ prefix. See https://tik.tools/docs"` | N/A |
| **TikTools (`tik.tools`)** | `GET /api/ranks/global`, `/api/ranks/MENA` | `404 Not Found` | Nuxt 404 JSON (`Page not found`) | **NO** |
| **EulerStream (`tiktok.eulerstream.com`)** | `GET /webcast/rankings` | `401 Unauthorized` | `"This endpoint requires a Business plan. Purchase one at https://www.eulerstream.com/pricing."` | **NO** (Paid Business plan required) |

---

## 2. Capability Matrix (Documented vs. Live-Verified)

| Requirement | TikTools (`api.tik.tools`) | EulerStream (`tiktok.eulerstream.com`) | Official TikTok APIs (Display / Research) |
| :--- | :--- | :--- | :--- |
| **Unauthenticated / Free Access** | **NO** — `403` without `x-api-key` (7-day Sandbox key requires signup; paid tiers start \$19–\$149/mo) | **NO** — `401` on `/webcast/rankings` (Business plan ~\$50/mo + add-ons) | **NO** — LIVE leaderboards are not exposed |
| **MENA Hourly Rankings** | **NOT VERIFIED LIVE** (Blocked by missing API key). Docs list `rank_type=0` (hourly) & `region=MENA` | **NOT VERIFIED LIVE** (Blocked by `401` Business paywall). Docs emphasize daily country boards | **UNAVAILABLE** |
| **A1 League Rankings** | **NOT VERIFIED LIVE** (Blocked by missing API key). Docs list `/webcast/leaderboard/league` with `class=2000` (`A1`) requiring **Ultra** plan (~\$149/mo) | **NOT CONFIRMED** in public docs | **UNAVAILABLE** |
| **Data Masking on Free/Sandbox** | Documented: Sandbox masks ranks beyond Top 10; Pro (\$49/mo) unmasks Top 99; Ultra (\$149/mo) unmasks League | Blocked at `401` without Business plan | N/A |
| **Actual Payload Fields & Freshness** | **NOT VERIFIED LIVE** (No key available) | **NOT VERIFIED LIVE** (No Business key) | N/A |

---

## 3. Acceptance Criteria Verdict (Workstream A)

- **Genuine MENA hourly ranking data accessible without payment?** **NO / BLOCKED.** Live probes returned `403 Forbidden` (TikTools) and `401 Unauthorized` (EulerStream).
- **Genuine A1 league ranking data accessible without payment?** **NO / BLOCKED.** Documented as requiring TikTools **Ultra** (paid tier) and blocked at `403` without an API key.
- **Required Action for Phase 1B:** Project owner must supply a legitimate TikTools Sandbox/Pro/Ultra API key (or approve the subscription) so exact JSON schemas, `rank_type=0` hourly MENA behavior, and `class=2000` A1 League fields can be verified before building the Ranking Center.
