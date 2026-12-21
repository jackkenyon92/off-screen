"""Turn an online video into a podcast episode.

Usage: python scripts/add_episode.py <video link>

Downloads the audio with yt-dlp, makes a small MP3 with ffmpeg,
uploads it to the "episodes" release on GitHub, records it in
episodes.json and rebuilds the feed (docs/feed.xml).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes.json"
RELEASE_TAG = "episodes"


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=True, **kw)


def slugify(text):
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text[:60] or "episode"


def load_episodes():
    if EPISODES.exists():
        return json.loads(EPISODES.read_text())
    return []


def main(url):
    episodes = load_episodes()
    if any(e["source_url"] == url for e in episodes):
        print("Already in the feed:", url)
        return

    work = Path(tempfile.mkdtemp())
    # 1. Read the video's details without downloading it.
    info = json.loads(subprocess.run(
        ["yt-dlp", "--dump-single-json", "--no-playlist", url],
        check=True, capture_output=True, text=True).stdout)
    if info.get("_type") == "playlist" and info.get("entries"):
        info = info["entries"][0]

    title = info.get("title") or "Untitled talk"
    date = info.get("upload_date") or datetime.now(timezone.utc).strftime("%Y%m%d")
    slug = f"{date}-{slugify(title)}"

    # 2. Download the audio and shrink it to a podcast-sized MP3
    #    (mono, 64 kbps: about 30 MB per hour of talk).
    run(["yt-dlp", "--no-playlist", "-f", "bestaudio/best",
         "-o", str(work / "source.%(ext)s"), info.get("webpage_url") or url])
    source = next(work.glob("source.*"))
    mp3 = work / f"{slug}.mp3"
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(source), "-vn",
         "-ac", "1", "-b:a", "64k", "-metadata", f"title={title}", str(mp3)])

    duration = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(mp3)],
        check=True, capture_output=True, text=True).stdout.strip())

    # 3. Upload the MP3 to the GitHub release that holds all episodes.
    repo = os.environ["GITHUB_REPOSITORY"]
    if subprocess.run(["gh", "release", "view", RELEASE_TAG, "-R", repo],
                      capture_output=True).returncode != 0:
        run(["gh", "release", "create", RELEASE_TAG, "-R", repo,
             "--title", "Episodes", "--notes", "Audio files for the podcast feed."])
    run(["gh", "release", "upload", RELEASE_TAG, str(mp3), "-R", repo, "--clobber"])

    # 4. Record the episode and rebuild the feed.
    episodes.append({
        "title": title,
        "description": (info.get("description") or "").strip()[:4000],
        "source_url": url,
        "page_url": info.get("webpage_url") or url,
        "channel": info.get("channel") or info.get("uploader") or "",
        "image": info.get("thumbnail") or "",
        "published": datetime.strptime(date, "%Y%m%d").replace(
            hour=12, tzinfo=timezone.utc).isoformat(),
        "added": datetime.now(timezone.utc).isoformat(),
        "file": mp3.name,
        "bytes": mp3.stat().st_size,
        "seconds": int(duration),
        "audio_url": f"https://github.com/{repo}/releases/download/{RELEASE_TAG}/{mp3.name}",
    })
    EPISODES.write_text(json.dumps(episodes, indent=2, ensure_ascii=False) + "\n")
    run([sys.executable, str(ROOT / "scripts" / "build_feed.py")])
    print(f"Added: {title}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1].strip())
