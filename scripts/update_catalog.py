#!/usr/bin/env python3
"""
Updates catalog.json in this repository:
1. Auto-scans wallpapers/<deity>/ for .jpg/.jpeg/.png/.webp images and builds CDN URLs.
2. If YOUTUBE_API_KEY is set, fetches embeddable devotional videos via the official
   YouTube Data API v3 and updates the tracks array.

Zero API keys are ever shipped in the Flutter app.
"""
import datetime
import html
import json
import os
import sys
import urllib.parse
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
CATALOG_PATH = os.path.join(REPO_ROOT, "catalog.json")
WALLPAPERS_DIR = os.path.join(REPO_ROOT, "wallpapers")
CDN_BASE = "https://cdn.jsdelivr.net/gh/Himanshu-2030/bhakti-library@main"

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")

DEITY_LABELS = {
    "ganesh": ("श्री गणेश", "Shri Ganesh", "assets/images/ganesh_ji.jpg"),
    "hanuman": ("श्री हनुमान", "Shri Hanuman", "assets/images/hanuman_ji.jpg"),
    "shiv": ("भगवान शिव", "Lord Shiva", "assets/images/shiv_ji.jpg"),
    "krishna": ("राधा कृष्ण", "Radha Krishna", "assets/images/radha_krishna.jpg"),
    "ram": ("श्री राम", "Shri Ram", "assets/images/hanuman_ji.jpg"),
    "durga": ("माँ दुर्गा", "Maa Durga", "assets/images/puja_thali.jpg"),
    "lakshmi": ("माँ लक्ष्मी", "Maa Lakshmi", "assets/images/puja_thali.jpg"),
    "saraswati": ("माँ सरस्वती", "Maa Saraswati", "assets/images/puja_thali.jpg"),
    "vishnu": ("भगवान विष्णु", "Lord Vishnu", "assets/images/puja_thali.jpg"),
    "shani": ("शनि देव", "Shani Dev", "assets/images/shiv_ji.jpg"),
    "surya": ("सूर्य देव", "Surya Dev", "assets/images/puja_thali.jpg"),
    "kartikeya": ("भगवान कार्तिकेय", "Lord Kartikeya", "assets/images/puja_thali.jpg"),
    "sai_baba": ("शिरडी साईं बाबा", "Shirdi Sai Baba", "assets/images/puja_thali.jpg"),
    "general": ("मंदिर एवं भक्ति", "Temple & Bhakti", "assets/images/puja_thali.jpg"),
}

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


def scan_wallpapers(existing_wallpapers):
    """Scans wallpapers/<deity>/ folders and merges with any non-folder entries."""
    found = []
    seen_ids = set()

    if os.path.isdir(WALLPAPERS_DIR):
        for deity_id in sorted(os.listdir(WALLPAPERS_DIR)):
            folder = os.path.join(WALLPAPERS_DIR, deity_id)
            if not os.path.isdir(folder):
                continue
            hi_name, en_name, fallback_asset = DEITY_LABELS.get(
                deity_id, (deity_id.title(), deity_id.title(), "assets/images/puja_thali.jpg")
            )
            for fname in sorted(os.listdir(folder)):
                if fname.startswith(".") or not fname.lower().endswith(IMAGE_EXTS):
                    continue
                stem = os.path.splitext(fname)[0]
                pretty = stem.replace("_", " ").replace("-", " ").title()
                wp_id = f"wp_{deity_id}_{stem}".lower()
                if wp_id in seen_ids:
                    continue
                seen_ids.add(wp_id)
                rel_path = f"wallpapers/{deity_id}/{urllib.parse.quote(fname)}"
                found.append({
                    "id": wp_id,
                    "deityId": deity_id,
                    "titleHi": f"{hi_name} वॉलपेपर",
                    "titleEn": f"{en_name} • {pretty}",
                    "subtitleHi": "HD वॉलपेपर • डाउनलोड करें",
                    "subtitleEn": "HD Wallpaper • Free Download",
                    "imageUrl": f"{CDN_BASE}/{rel_path}",
                    "imageAsset": fallback_asset,
                })

    if found:
        return found
    return existing_wallpapers


def fetch_videos(api_key: str, query: str, max_results: int = 12):
    params = urllib.parse.urlencode({
        "part": "snippet",
        "type": "video",
        "videoEmbeddable": "true",
        "safeSearch": "strict",
        "maxResults": str(max_results),
        "q": query,
        "key": api_key,
    })
    url = f"https://www.googleapis.com/youtube/v3/search?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("items", [])


def update_tracks(existing_tracks, api_key: str):
    if not api_key:
        print("INFO: YOUTUBE_API_KEY not set — keeping existing tracks unchanged.")
        return existing_tracks

    tracks = []
    seen_ids = set()

    for t in existing_tracks:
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
                items = fetch_videos(api_key, q, max_results=12)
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
    return tracks


def main():
    existing = {"version": 2, "wallpapers": [], "ringtones": [], "tracks": []}
    if os.path.exists(CATALOG_PATH):
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            existing = json.load(f)

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    wallpapers = scan_wallpapers(existing.get("wallpapers", []))
    tracks = update_tracks(existing.get("tracks", []), api_key)

    updated = {
        "version": existing.get("version", 2),
        "updatedAt": datetime.date.today().isoformat(),
        "note": "Auto-updated via GitHub Actions (wallpapers auto-scan + YouTube Data API v3). Zero API keys in Flutter.",
        "wallpapers": wallpapers,
        "ringtones": existing.get("ringtones", []),
        "tracks": tracks,
    }

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(updated, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Wallpapers: {len(wallpapers)} | Tracks: {len(tracks)}")


if __name__ == "__main__":
    main()
