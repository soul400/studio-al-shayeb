"""
TEMPORARY PHASE 1A FREE API VALIDATION SCRIPT — NOT PRODUCTION CODE.
Probes EulerStream public/Community endpoints without payment, credentials,
or auth/CAPTCHA bypass.
"""
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

ENDPOINTS = [
    ("euler_rate_limits", "https://tiktok.eulerstream.com/webcast/rate_limits"),
    ("euler_webcast_rankings", "https://tiktok.eulerstream.com/webcast/rankings"),
    ("euler_webcast_leaderboard", "https://tiktok.eulerstream.com/webcast/leaderboard"),
    ("euler_catalog_leaderboards", "https://tiktok.eulerstream.com/tiktok/leaderboards"),
    ("euler_webcast_fetch", "https://tiktok.eulerstream.com/webcast/fetch?client=ttlive-python"),
    ("euler_api_rate_limits", "https://api.eulerstream.com/webcast/rate_limits"),
]

results = {
    "tested_at_utc": datetime.now(timezone.utc).isoformat(),
    "probes": []
}

for name, url in ENDPOINTS:
    entry = {"name": name, "url": url, "status": None, "headers": {}, "body_preview": None, "error": None}
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "StudioAlShayeb-Phase1A-FreeValidation/1.0", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            entry["status"] = resp.status
            for h in ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Content-Type"):
                if resp.headers.get(h):
                    entry["headers"][h] = resp.headers.get(h)
            entry["body_preview"] = resp.read(2048).decode("utf-8", errors="replace")[:500]
    except urllib.error.HTTPError as e:
        entry["status"] = e.code
        entry["error"] = str(e.reason)
        for h in ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Content-Type"):
            if e.headers.get(h):
                entry["headers"][h] = e.headers.get(h)
        try:
            entry["body_preview"] = e.read(1024).decode("utf-8", errors="replace")[:500]
        except Exception:
            pass
    except Exception as e:
        entry["error"] = str(e)
    results["probes"].append(entry)

print(json.dumps(results, indent=2, ensure_ascii=False))
