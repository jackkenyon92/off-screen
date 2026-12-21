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
import urllib.request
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


def read_info(url):
    """Ask yt-dlp for the video's details, or None if it can't read the link."""
    print("Reading", url, flush=True)
    result = subprocess.run(["yt-dlp", "--dump-single-json", "--no-playlist", url],
                            capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr.strip()[-1500:], flush=True)
        return None
    return json.loads(result.stdout)


def embedded_videos(url):
    """Find videos embedded in a web page (YouTube, Vimeo, Brightcove, direct files)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"})
    try:
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    except Exception as err:  # noqa: BLE001
        print("Couldn't open the page:", err, flush=True)
        return []
    found = []
    for vid in re.findall(r"(?:youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=)|youtu\.be/)"
                          r"([A-Za-z0-9_-]{11})", html):
        found.append(f"https://www.youtube.com/watch?v={vid}")
    for vid in re.findall(r"player\.vimeo\.com/video/(\d+)", html):
        found.append(f"https://vimeo.com/{vid}")
    for m in re.findall(r"https?://players\.brightcove\.net/[^\s\"'<>]+", html):
        found.append(m.replace("&amp;", "&"))
    for m in re.findall(r"https?://[^\s\"'<>]+\.(?:mp4|m3u8|mp3|m4a)(?:\?[^\s\"'<>]*)?", html):
        found.append(m.replace("&amp;", "&"))
    found = list(dict.fromkeys(found))
    print("Embedded videos found:", found or "none", flush=True)
    if not found:
        for hint in sorted(set(re.findall(r"(?i)(brightcove|jwplayer|vimeo|youtube|kaltura|"
                                          r"wistia|vidyard|data-video-id=\"[^\"]+\"|"
                                          r"data-account=\"[^\"]+\")", html)))[:20]:
            print("  page mentions:", hint, flush=True)
    return found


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
    # 1. Read the video's details without downloading it. If yt-dlp can't
    #    read the page itself, look inside it for an embedded video.
    info = read_info(url)
    if info is None:
        for candidate in embedded_videos(url):
            info = read_info(candidate)
            if info:
                break
    if info is None:
        sys.exit(f"Couldn't find a video at {url}")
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
