"""Add downloaded talks to the podcast feed.

Usage: python scripts/add_to_feed.py [folder]   (default: inbox)

For each <name>.mp3 in the folder that has a matching <name>.info.json
(written by yt-dlp), moves the MP3 into docs/audio/, records the episode
in episodes.json and rebuilds docs/feed.xml.
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes.json"
AUDIO = ROOT / "docs" / "audio"


def main(folder):
    show = json.loads((ROOT / "show.json").read_text())
    site = show["site_url"].rstrip("/")
    episodes = json.loads(EPISODES.read_text()) if EPISODES.exists() else []
    known = {e["file"] for e in episodes}
    AUDIO.mkdir(parents=True, exist_ok=True)
    added = 0

    for mp3 in sorted(Path(folder).glob("*.mp3")):
        meta_path = mp3.with_suffix(".info.json")
        if not meta_path.exists():
            print("No details file for", mp3.name, "- skipping")
            continue
        info = json.loads(meta_path.read_text())
        if mp3.name in known:
            print("Already in the feed:", mp3.name)
            continue
        date = info.get("upload_date") or datetime.now(timezone.utc).strftime("%Y%m%d")
        source = info.get("webpage_url") or ""
        episodes.append({
            "title": info.get("title") or mp3.stem,
            "description": (info.get("description") or "").strip()[:4000],
            "source_url": source,
            "page_url": source,
            "channel": info.get("channel") or info.get("uploader") or "",
            "image": info.get("thumbnail") or "",
            "published": datetime.strptime(date, "%Y%m%d").replace(
                hour=12, tzinfo=timezone.utc).isoformat(),
            "added": datetime.now(timezone.utc).isoformat(),
            "file": mp3.name,
            "bytes": mp3.stat().st_size,
            "seconds": int(float(subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", str(mp3)],
                check=True, capture_output=True, text=True).stdout.strip())),
            "audio_url": f"{site}/audio/{mp3.name}",
        })
        shutil.move(str(mp3), AUDIO / mp3.name)
        meta_path.unlink()
        added += 1
        print("Added:", episodes[-1]["title"])

    EPISODES.write_text(json.dumps(episodes, indent=2, ensure_ascii=False) + "\n")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_feed.py")], check=True)
    print(f"{added} new episode(s).")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "inbox"))
