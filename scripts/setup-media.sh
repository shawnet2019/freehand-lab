#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MEDIA_DIR="$REPO_ROOT/challenges/03-ffmpeg/media"
OUTPUT_DIR="$REPO_ROOT/challenges/03-ffmpeg/output"

mkdir -p "$MEDIA_DIR" "$OUTPUT_DIR"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ERROR: ffmpeg is not installed. Run: sudo apt-get install -y ffmpeg" >&2
  exit 1
fi

echo "==> Generating synthetic test media in challenges/03-ffmpeg/media/..."

# 1. Main 15-second 720p test video with built-in frame counter/pattern + stereo 440Hz tone
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=1280x720:rate=30:duration=15" \
  -f lavfi -i "sine=frequency=440:sample_rate=48000:duration=15" \
  -c:v libx264 -pix_fmt yuv420p -preset ultrafast -crf 23 \
  -c:a aac -b:a 128k -ac 2 \
  -movflags +faststart \
  "$MEDIA_DIR/sample_clip.mp4"

# 2. Short 5-second intro clip (color bars + 523Hz tone) for concat exercises
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "smptebars=size=1280x720:rate=30:duration=5" \
  -f lavfi -i "sine=frequency=523:sample_rate=48000:duration=5" \
  -c:v libx264 -pix_fmt yuv420p -preset ultrafast -crf 23 \
  -c:a aac -b:a 128k -ac 2 \
  -movflags +faststart \
  "$MEDIA_DIR/intro_clip.mp4"

# 3. Quiet 8-second WAV audio clip (-26 dB) for loudness normalization practice
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "sine=frequency=330:sample_rate=44100:duration=8" \
  -af "volume=-26dB" \
  -c:a pcm_s16le \
  "$MEDIA_DIR/quiet_audio.wav"

echo "==> Synthetic media ready:"
ls -lh "$MEDIA_DIR"
