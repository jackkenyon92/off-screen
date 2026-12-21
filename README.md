# Off Screen

A personal podcast feed made from online talks and videos, for listening in Apple Podcasts.

**Feed address:** https://jackkenyon92.github.io/off-screen/feed.xml

## Adding a talk

- **iPhone:** share the video link to the "Add to Off Screen" shortcut.
- **GitHub:** open a new issue and paste the link as its title.
- **Claude:** ask Claude in the Developer project to add it.

The audio arrives in the feed in about 5 to 15 minutes.

## Following the show on iPhone

Apple Podcasts → Library → ••• (top right) → Follow a Show by URL → paste the feed address.

## How it works

`.github/workflows/add-episode.yml` runs `scripts/add_episode.py`, which uses
[yt-dlp](https://github.com/yt-dlp/yt-dlp) and ffmpeg to make a small MP3, stores it
in the `episodes` release, and rebuilds `docs/feed.xml`, which GitHub Pages serves.
Show details live in `show.json`.

For personal listening only. Please don't share the feed address.
