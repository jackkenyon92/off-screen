# Off Screen

A personal podcast feed made from online talks and videos, for listening in Apple Podcasts.

**Feed address:** https://jackkenyon92.github.io/off-screen/feed.xml

## Adding a talk

**YouTube talks (most of them):** YouTube blocks cloud computers, so the audio is
downloaded on Jack's Mac:

1. On the Mac, in this folder: `mac/add.sh <video link>` (first time only: `mac/setup.sh`).
2. The MP3 lands in `inbox/`. Then `python3 scripts/add_to_feed.py`, commit and push.

Or just ask Claude in the Developer project to add a link; it does both steps.

**Other sites:** open a new issue on GitHub and paste the link as its title. A GitHub
Action downloads it and adds it to the feed in about 5 minutes.

## Following the show on iPhone

Apple Podcasts → Library → ••• (top right) → Follow a Show by URL → paste the feed address.

## How it works

`mac/add.sh` uses [yt-dlp](https://github.com/yt-dlp/yt-dlp) and ffmpeg to make a small
mono MP3 (about 30 MB an hour). `scripts/add_to_feed.py` moves it to `docs/audio/` and
rebuilds `docs/feed.xml`; GitHub Pages serves both. `mac/setup.sh` puts the tools in
`bin/`, inside this folder only.
Show details live in `show.json`.

For personal listening only. Please don't share the feed address.
