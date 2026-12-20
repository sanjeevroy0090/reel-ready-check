#!/usr/bin/env python3
"""Check whether a video file is ready to upload as a vertical short.

Uses ffprobe (from FFmpeg) to read the file locally. Nothing is uploaded.

Usage:
    python3 reel_ready_check.py video.mp4
    python3 reel_ready_check.py video.mp4 --json
    python3 reel_ready_check.py video.mp4 --max-duration 90

Exit codes: 0 = ready, 1 = warnings only, 2 = not ready / could not check.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

PASS = "PASS"
WARN = "WARN"
FAIL = "FAIL"


def probe(path: Path) -> dict:
    """Return ffprobe output for *path* as a dict."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError(
            "ffprobe not found. Install FFmpeg first: https://ffmpeg.org/download.html"
        )
    result = subprocess.run(
        [
            ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"ffprobe could not read {path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def _fps(stream: dict) -> float | None:
    rate = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or ""
    if "/" in rate:
        num, den = rate.split("/", 1)
        try:
            return float(num) / float(den) if float(den) else None
        except ValueError:
            return None
    try:
        return float(rate)
    except (TypeError, ValueError):
        return None


def check_video(info: dict, file_size_bytes: int, max_duration: float = 180.0) -> list[dict]:
    """Run readiness checks on ffprobe *info*. Returns a list of check dicts."""
    checks: list[dict] = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"name": name, "status": status, "detail": detail})

    streams = info.get("streams", [])
    fmt = info.get("format", {})
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if video is None:
        add("video stream", FAIL, "no video stream found")
        return checks

    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    add("resolution", PASS if width and height else FAIL, f"{width}x{height}")

    if width and height:
        ratio = width / height
        target = 9 / 16
        if abs(ratio - target) <= 0.02:
            add("aspect ratio", PASS, f"{ratio:.3f} (9:16 vertical)")
        elif height > width:
            add("aspect ratio", WARN, f"{ratio:.3f} vertical, but not exactly 9:16")
        else:
            add("aspect ratio", FAIL, f"{ratio:.3f} is not vertical 9:16")

        if width >= 720 and height >= 1280:
            add("sharpness", PASS, "at least 720x1280")
        elif width >= 540 and height >= 960:
            add("sharpness", WARN, "below 720x1280, may look soft on large phones")
        else:
            add("sharpness", FAIL, "below 540x960, too small for a full-screen short")

    try:
        duration = float(fmt.get("duration") or video.get("duration") or 0)
    except (TypeError, ValueError):
        duration = 0.0
    if duration <= 0:
        add("duration", FAIL, "duration could not be read")
    elif duration <= max_duration:
        add("duration", PASS, f"{duration:.1f}s (limit {max_duration:.0f}s)")
    else:
        add("duration", WARN, f"{duration:.1f}s is over the {max_duration:.0f}s short limit")

    fps = _fps(video)
    if fps is None:
        add("frame rate", WARN, "frame rate could not be read")
    elif 24 <= fps <= 60:
        add("frame rate", PASS, f"{fps:.2f} fps")
    else:
        add("frame rate", WARN, f"{fps:.2f} fps is outside the usual 24-60 range")

    codec = video.get("codec_name", "unknown")
    if codec in {"h264", "hevc", "av1", "vp9"}:
        add("video codec", PASS, codec)
    else:
        add("video codec", WARN, f"{codec} may be re-encoded or rejected by some platforms")

    if audio is None:
        add("audio", WARN, "no audio track (fine only if the short is meant to be silent)")
    else:
        add(
            "audio",
            PASS,
            f"{audio.get('codec_name', 'unknown')}, "
            f"{audio.get('sample_rate', '?')} Hz, {audio.get('channels', '?')} channel(s)",
        )

    size_mb = file_size_bytes / (1024 * 1024)
    if size_mb <= 250:
        add("file size", PASS, f"{size_mb:.1f} MB")
    else:
        add("file size", WARN, f"{size_mb:.1f} MB is large; upload may be slow on mobile data")

    return checks


def verdict(checks: list[dict]) -> tuple[str, int]:
    if any(c["status"] == FAIL for c in checks):
        return "NOT READY", 2
    if any(c["status"] == WARN for c in checks):
        return "READY WITH WARNINGS", 1
    return "READY", 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check if a video is ready to upload as a vertical short (9:16)."
    )
    parser.add_argument("video", help="path to the video file, e.g. reel.mp4")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--max-duration",
        type=float,
        default=180.0,
        help="warn if the video is longer than this many seconds (default: 180)",
    )
    args = parser.parse_args(argv)

    path = Path(args.video)
    if not path.is_file():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 2

    try:
        info = probe(path)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    checks = check_video(info, path.stat().st_size, max_duration=args.max_duration)
    result, code = verdict(checks)

    if args.json:
        print(json.dumps({"file": str(path), "verdict": result, "checks": checks}, indent=2))
    else:
        print(f"File: {path}")
        for check in checks:
            print(f"  [{check['status']}] {check['name']}: {check['detail']}")
        print(f"Verdict: {result}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
