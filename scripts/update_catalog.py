#!/usr/bin/env python3
"""
Fetches embeddable Hindu devotional videos via the official YouTube Data API v3
and updates catalog.json in this repository.

Runs in GitHub Actions with YOUTUBE_API_KEY stored in GitHub Secrets.
Zero API keys are ever shipped in the Flutter app.
"""
import datetime
import html
import json
import os
import sys
import urllib.parse
import urllib.request

API_KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
if not API_KEY:
    print("ERROR: YOUTUBE_API_KEY environment variable is not set.", file=sys.stderr)
    sys.exit(1)

CATALOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "catalog.json")

DEITIES = [
    ("ganesh", "Lord Ganesh", "assets/images/ganesh_ji.jpg"),
    ("hanuman", "Lord Hanuman", "assets/images/hanuman_ji.jpg"),
    ("shiv", "Lord Shiva", "assets/images/shiv_ji.jpg"),
    ("krishna", "Radha Krishna", "assets/images/radha_krishna.jpg"),
    ("ram", "Shri Ram", "assets/images/hanuman_ji.jpg"),
    ("mata", "Maa Durga Lakshmi", "assets/images/puja_thali.jpg"),
    ("vishnu", "Lord Vishnu Lakshmi", "assets/images/puja_thali.jpg"),
]

CATEGORIES = [
    ("aarti", "popular Hindi aarti", "आरती", "Aarti"),
    ("bhajan", "popular Hindi bhajan", "भजन", "Bhajan"),
    ("chalisa", "popular Hindi chalisa", "चालीसा", "Chalisa"),
    ("mantra", "popular Sanskrit mantra chanting", "मंत्र", "Mantra"),
]


def fetch_videos(query: str, max_results: int = 12):
    params = urllib.parse.urlencode({
        "part": "snippet",
        "type": "video",
        "videoEmbeddable": "true",
        "safeSearch": "strict",
        "maxResults": str(max_results),
        "q": query,
        "key": API_KEY,
    })
    url = f"https://www.googleapis.com/youtube/v3/search?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("items", [])


def main():
    existing = {"version": 2, "wallpapers": [], "ringtones": [], "tracks": []}
    if os.path.exists(CATALOG_PATH):
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            existing = json.load(f)

    tracks = []
    seen_ids = set()

    # Keep any existing curated tracks that don't come from automated yt_ entries
    for t in existing.get("tracks", []):
        tid = t.get("id", "")
        if not tid.startswith("yt_"):
            yt_id = t.get("youtubeId")
            if yt_id:
                seen_ids.add(yt_id)
            tracks.append(t)

    for deity_id, deity_query, img_asset in DEITIES:
        for cat_id, cat_query, cat_hi, cat_en in CATEGORIES:
            q = f"{deity_query} {cat_query}"
            try:
                items = fetch_videos(q, max_results=12)
            except Exception as exc:
                print(f"WARN: failed query '{q}': {exc}", file=sys.stderr)
                continue

            added = 0
            for item in items:
                video_id = item.get("id", {}).get("videoId")
                snippet = item.get("snippet", {})
                if not video_id or video_id in seen_ids:
                    continue
                seen_ids.add(video_id)
                title = html.unescape(snippet.get("title", "")).strip()
                channel = html.unescape(snippet.get("channelTitle", "Devotional")).strip()
                thumbs = snippet.get("thumbnails", {})
                thumb_url = (
                    thumbs.get("high", {}).get("url")
                    or thumbs.get("medium", {}).get("url")
                    or thumbs.get("default", {}).get("url")
                )
                tracks.append({
                    "id": f"yt_{video_id}",
                    "deityId": deity_id,
                    "category": cat_id,
                    "titleHi": title,
                    "titleEn": title,
                    "subtitleHi": f"{cat_hi} • {channel}",
                    "subtitleEn": f"{cat_en} • {channel}",
                    "authorHi": channel,
                    "authorEn": channel,
                    "durationSeconds": 0,
                    "imageAsset": img_asset,
                    "imageUrl": thumb_url,
                    "audioAsset": "",
                    "youtubeId": video_id,
                    "lyricsTagHi": "",
                    "lyricsTagEn": "",
                    "stanzasHi": [],
                    "stanzasEn": [],
                })
                added += 1
            print(f"{deity_id}/{cat_id}: added {added} videos")

    updated = {
        "version": existing.get("version", 2),
        "updatedAt": datetime.date.today().isoformat(),
        "note": "Auto-updated via GitHub Actions using official YouTube Data API v3. Zero API keys in Flutter.",
        "wallpapers": existing.get("wallpapers", []),
        "ringtones": existing.get("ringtones", []),
        "tracks": tracks,
    }

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(updated, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Total tracks written: {len(tracks)}")


if __name__ == "__main__":
    main()
