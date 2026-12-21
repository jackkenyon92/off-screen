"""Build docs/feed.xml (the podcast feed) from episodes.json and show.json."""
import json
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent


def tag(name, value, **attrs):
    a = "".join(f' {k.replace("_", ":")}="{escape(str(v), {chr(34): "&quot;"})}"'
                for k, v in attrs.items())
    if value is None:
        return f"<{name}{a}/>"
    return f"<{name}{a}>{escape(str(value))}</{name}>"


def duration(seconds):
    h, rest = divmod(int(seconds), 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}"


def main():
    show = json.loads((ROOT / "show.json").read_text())
    episodes = json.loads((ROOT / "episodes.json").read_text()) \
        if (ROOT / "episodes.json").exists() else []
    site = show["site_url"].rstrip("/")

    items = []
    for e in sorted(episodes, key=lambda e: e["added"], reverse=True):
        notes = e["description"]
        if e.get("channel"):
            notes = f"From {e['channel']}.\n\n{notes}"
        notes = f"{notes}\n\nOriginal: {e['page_url']}".strip()
        items.append("\n".join([
            "<item>",
            tag("title", e["title"]),
            tag("description", notes),
            tag("itunes:summary", notes),
            tag("link", e["page_url"]),
            tag("guid", e["audio_url"], isPermaLink="false"),
            tag("pubDate", format_datetime(datetime.fromisoformat(e["added"]))),
            tag("enclosure", None, url=e["audio_url"], length=e["bytes"], type="audio/mpeg"),
            tag("itunes:duration", duration(e["seconds"])),
            tag("itunes:image", None, href=e["image"]) if e.get("image") else "",
            tag("itunes:explicit", "false"),
            "</item>",
        ]))

    xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" '
        'xmlns:atom="http://www.w3.org/2005/Atom">',
        "<channel>",
        tag("title", show["title"]),
        tag("description", show["description"]),
        tag("link", site),
        tag("language", "en"),
        tag("itunes:author", show["author"]),
        tag("itunes:block", "Yes"),
        tag("itunes:explicit", "false"),
        tag("itunes:image", None, href=f"{site}/cover.jpg"),
        tag("itunes:category", None, text="Education"),
        tag("atom:link", None, href=f"{site}/feed.xml", rel="self", type="application/rss+xml"),
        *items,
        "</channel>",
        "</rss>",
        "",
    ])
    (ROOT / "docs" / "feed.xml").write_text(xml)
    print(f"Feed has {len(items)} episode(s).")


if __name__ == "__main__":
    main()
