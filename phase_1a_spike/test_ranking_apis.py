"""
TEMPORARY PHASE 1A VALIDATION SCRIPT — NOT PRODUCTION CODE.
Probes Tik.Tools /webcast/ and EulerStream public endpoints without payment or auth bypass.
"""
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

ENDPOINTS = [
    ("tiktools_webcast_rankings", "https://api.tik.tools/webcast/rankings"),
    ("tiktools_webcast_ranks", "https://api.tik.tools/webcast/ranks"),
    ("tiktools_webcast_leaderboard", "https://api.tik.tools/webcast/leaderboard"),
    ("tiktools_webcast_league", "https://api.tik.tools/webcast/league"),
    ("tiktools_webcast_health", "https://api.tik.tools/webcast/health"),
    ("tiktools_site_ranks", "https://tik.tools/api/leaderboard"),
    ("tiktools_site_ranking", "https://tik.tools/api/ranking"),
    ("eulerstream_health", "https://tiktok.eulerstream.com/health"),
]

results = {
    "tested_at_utc": datetime.now(timezone.utc).isoformat(),
    "probes": []
}

for name, url in ENDPOINTS:
    entry = {"name": name, "url": url, "status": None, "error": None, "body_preview": None}
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "StudioAlShayeb-Phase1A-Validation/1.0", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            entry["status"] = resp.status
            raw = resp.read(4096).decode("utf-8", errors="replace")
            entry["body_preview"] = raw[:500]
    except urllib.error.HTTPError as e:
        entry["status"] = e.code
        entry["error"] = str(e.reason)
        try:
            entry["body_preview"] = e.read(1024).decode("utf-8", errors="replace")[:500]
        except Exception:
            pass
    except Exception as e:
        entry["error"] = str(e)
    results["probes"].append(entry)

print(json.dumps(results, indent=2, ensure_ascii=False))
