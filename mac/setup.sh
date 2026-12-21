#!/bin/bash
# Put the download tools (yt-dlp, ffmpeg, ffprobe, deno) in bin/ inside this
# folder. Nothing is installed anywhere else on the Mac.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p bin && cd bin
arch=$(uname -m)   # arm64 (Apple silicon) or x86_64 (Intel)

curl -sSL -o yt-dlp https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos
chmod +x yt-dlp

if [ "$arch" = arm64 ]; then d=deno-aarch64-apple-darwin.zip; else d=deno-x86_64-apple-darwin.zip; fi
curl -sSL -o deno.zip "https://github.com/denoland/deno/releases/latest/download/$d"
unzip -oq deno.zip && rm deno.zip

for tool in ffmpeg ffprobe; do
  if [ "$arch" = arm64 ]; then
    curl -sSL -o "$tool.zip" "https://ffmpeg.martin-riedl.de/redirect/latest/macos/arm64/release/$tool.zip"
  else
    curl -sSL -o "$tool.zip" "https://ffmpeg.martin-riedl.de/redirect/latest/macos/amd64/release/$tool.zip"
  fi
  unzip -oq "$tool.zip" && rm "$tool.zip"
done
chmod +x ffmpeg ffprobe deno
xattr -d com.apple.quarantine yt-dlp ffmpeg ffprobe deno 2>/dev/null || true
./yt-dlp --version && ./ffmpeg -version | head -1 && ./deno --version | head -1
