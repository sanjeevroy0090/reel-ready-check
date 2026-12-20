# reel-ready-check

A tiny, free command-line tool that checks whether a video file is ready to
upload as a vertical short (Facebook Reel, YouTube Short, Instagram Reel)
**before** you upload it — so you find out about a wrong aspect ratio, a
missing audio track, or a too-small resolution on your own machine instead of
after posting.

Everything runs locally with [FFmpeg](https://ffmpeg.org)'s `ffprobe`.
Nothing is uploaded anywhere. No account, no API key, no dependencies beyond
Python 3.10+ and FFmpeg.

## Why

Short-form creators often export a video, upload it, and only then notice it
is landscape, blurry, silent, or longer than the platform's short limit.
Re-exporting and re-uploading wastes time and mobile data. This tool gives a
plain PASS / WARN / FAIL report in under a second.

## Install

1. Install [FFmpeg](https://ffmpeg.org/download.html) (includes `ffprobe`).
2. Download `reel_ready_check.py` from this repository, or clone it:

```bash
git clone https://github.com/sanjeevroy0090/reel-ready-check.git
cd reel-ready-check
```

## Usage

```bash
python3 reel_ready_check.py my-reel.mp4
```

Example output:

```text
File: my-reel.mp4
  [PASS] resolution: 1080x1920
  [PASS] aspect ratio: 0.562 (9:16 vertical)
  [PASS] sharpness: at least 720x1280
  [PASS] duration: 42.5s (limit 180s)
  [PASS] frame rate: 30.00 fps
  [PASS] video codec: h264
  [PASS] audio: aac, 48000 Hz, 2 channel(s)
  [PASS] file size: 18.4 MB
Verdict: READY
```

Options:

```bash
# Machine-readable report (for scripts and automation)
python3 reel_ready_check.py my-reel.mp4 --json

# Warn if the video is longer than 90 seconds
python3 reel_ready_check.py my-reel.mp4 --max-duration 90
```

Exit codes: `0` = ready, `1` = ready with warnings, `2` = not ready or the
file could not be checked. That makes it easy to use in a batch script before
a day's uploads:

```bash
for f in reels/*.mp4; do python3 reel_ready_check.py "$f" || echo "fix: $f"; done
```

## What it checks

- A video stream exists
- Resolution and 9:16 vertical aspect ratio
- Sharpness (at least 720x1280 recommended, below 540x960 fails)
- Duration against a limit you choose (default 180 seconds)
- Frame rate in the usual 24–60 fps range
- A widely supported video codec (H.264, HEVC, AV1, VP9)
- An audio track is present (warning only — silent shorts are allowed)
- File size (warning over 250 MB, for slow mobile uploads)

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- Loudness check (integrated LUFS / true peak) for voice-over shorts
- Cover/thumbnail image check (size and aspect ratio)
- Batch folder mode with a summary table

Ideas and bug reports are welcome — please open an issue with the tool's
output (the `--json` report helps a lot).

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, ship it in your own workflow.
