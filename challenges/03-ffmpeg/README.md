# Challenge 3: `ffmpeg` Basics

Practice inspecting, trimming, converting, normalizing, and subtitling video and audio files with Microsoft FreeHand.

## Included Synthetic Media

On Codespace creation, `scripts/setup-media.sh` generates lightweight synthetic test files in `challenges/03-ffmpeg/media/` (ignored by git):

- `media/sample_clip.mp4` — 15s, 1280×720, 30 fps H.264 video + 440 Hz stereo AAC audio
- `media/intro_clip.mp4` — 5s, 1280×720, 30 fps color bars + 523 Hz stereo AAC audio
- `media/quiet_audio.wav` — 8s quiet WAV audio (`-26 dB`) for loudness normalization
- `subtitles_broken.srt` — 4 subtitle cues shifted **3 seconds too late**

If `media/` is ever missing, regenerate it anytime:

```bash
bash scripts/setup-media.sh
```

---

## Tasks to Give FreeHand

Save all outputs into `challenges/03-ffmpeg/output/`. Try these beginner prompts one at a time:

### Task 1 — Inspect Media with `ffprobe`
> "Use `ffprobe` to inspect all files in `challenges/03-ffmpeg/media/`. Summarize each file's duration, resolution, frame rate, video/audio codecs, bitrate, and mean audio volume."

### Task 2 — Trim & Convert
> "Trim `challenges/03-ffmpeg/media/sample_clip.mp4` from `00:00:03` to `00:00:10` and save it as `challenges/03-ffmpeg/output/trimmed_480p.mp4` scaled down to 480p width-auto (keeping aspect ratio). Verify the resulting duration and dimensions with `ffprobe`."

### Task 3 — Extract & Normalize Audio
> "Extract the audio from `challenges/03-ffmpeg/media/sample_clip.mp4` to `challenges/03-ffmpeg/output/sample_audio.mp3`, and normalize `challenges/03-ffmpeg/media/quiet_audio.wav` to `-14 LUFS` using ffmpeg's `loudnorm` filter as `challenges/03-ffmpeg/output/normalized.wav`. Show before and after loudness measurements."

### Task 4 — Fix & Burn Subtitles
> "`challenges/03-ffmpeg/subtitles_broken.srt` is shifted 3 seconds too late (so the last cue goes past 15s). Shift all timestamps 3 seconds earlier into `challenges/03-ffmpeg/output/subtitles_fixed.srt`, then burn those subtitles into `challenges/03-ffmpeg/media/sample_clip.mp4` as `challenges/03-ffmpeg/output/subtitled.mp4`."

### Task 5 — Thumbnail Contact Sheet & Concatenation
> "Create a 2×2 thumbnail grid image (`challenges/03-ffmpeg/output/contact_sheet.png`) from `sample_clip.mp4`, and concatenate `intro_clip.mp4` followed by `sample_clip.mp4` into `challenges/03-ffmpeg/output/combined.mp4` (verify the combined duration is ~20 seconds)."
