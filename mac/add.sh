#!/bin/bash
# Download a talk's audio on this Mac into inbox/, ready for the feed.
# Usage: mac/add.sh <video link>
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/bin:$PATH"
url="${1:?Give a video link}"
mkdir -p inbox

fetch() {
  yt-dlp --no-playlist -f "bestaudio/best" -x --audio-format mp3 \
    --audio-quality 64K --postprocessor-args "ExtractAudio:-ac 1" \
    --write-info-json --no-write-playlist-metafiles \
    -o "inbox/%(upload_date>%Y%m%d|00000000)s-%(title).60B.%(ext)s" \
    --restrict-filenames "$1"
}

if ! fetch "$url"; then
  echo "Looking for a video inside the page..."
  ids=$(curl -sL -A "Mozilla/5.0 (Macintosh)" "$url" \
        | grep -oE '(youtube(-nocookie)?\.com/(embed/|watch\?v=)|youtu\.be/)[A-Za-z0-9_-]{11}' \
        | grep -oE '[A-Za-z0-9_-]{11}$' | awk '!seen[$0]++')
  [ -n "$ids" ] || { echo "No video found on that page."; exit 1; }
  first=$(echo "$ids" | head -n1)
  echo "Using the page's first video: https://www.youtube.com/watch?v=$first"
  fetch "https://www.youtube.com/watch?v=$first"
fi
ls -lh inbox/
