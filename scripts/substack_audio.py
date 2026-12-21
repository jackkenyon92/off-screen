"""Fetch a Substack post's audio into inbox/ with a matching .info.json.

Usage: python3 scripts/substack_audio.py <post link>
Exit 0 = done, 2 = not a Substack post with audio (caller should try other ways).
"""
import json, os, re, subprocess, sys, tempfile, urllib.request
from urllib.parse import urlparse

UA = {"User-Agent": "Mozilla/5.0 (Macintosh)"}


def get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            return json.load(r)
    except Exception:
        return None


def find_post(link):
    m = re.search(r"substack\.com/(?:home|inbox)/post/p-(\d+)", link)
    if m:
        data = get_json(f"https://substack.com/api/v1/posts/by-id/{m.group(1)}") or {}
        post = data.get("post")
        if isinstance(post, dict) and data.get("publication"):
            post.setdefault("publication", data["publication"])
        return post
    u = urlparse(link)
    m = re.match(r"/p/([^/?#]+)", u.path)
    if m and u.netloc:
        return get_json(f"https://{u.netloc}/api/v1/posts/{m.group(1)}")
    return None


def pick_audio(post):
    items = [a for a in post.get("audio_items") or [] if a.get("status") == "completed" and a.get("audio_url")]
    for a in items:
        if a.get("type") == "voiceover":  # the author's own reading
            return a["audio_url"]
    if post.get("podcast_url"):
        return post["podcast_url"]
    return items[0]["audio_url"] if items else None


def main():
    post = find_post(sys.argv[1])
    if not post or not isinstance(post, dict):
        return 2
    audio = pick_audio(post)
    if not audio:
        print("That Substack post has no audio I can reach (it may be paywalled).")
        return 2
    title = post.get("title") or "Untitled"
    date = (post.get("post_date") or "")[:10].replace("-", "") or "00000000"
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("_")[:60] or "post"
    base = os.path.join("inbox", f"{date}-{stem}")
    byline = ", ".join(b.get("name", "") for b in post.get("publishedBylines") or [] if b.get("name"))
    pub = (post.get("publication") or {}).get("name") or ""
    url = post.get("canonical_url") or sys.argv[1]
    image = (post.get("cover_image") or "").replace("f_auto", "f_jpg")
    print(f"Substack post: {title} ({url})")

    os.makedirs("inbox", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "audio")
        subprocess.run(["curl", "-sSLf", "-A", UA["User-Agent"], "-o", raw, audio], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-ac", "1", "-b:a", "64k",
                        base + ".mp3"], check=True)
    info = {
        "title": title,
        "description": "\n\n".join(x for x in [post.get("subtitle") or "", url] if x),
        "webpage_url": url,
        "channel": pub or byline,
        "uploader": byline or pub,
        "thumbnail": image,
        "upload_date": date,
    }
    with open(base + ".info.json", "w") as f:
        json.dump(info, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
