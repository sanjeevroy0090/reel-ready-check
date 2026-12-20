import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reel_ready_check import FAIL, PASS, WARN, check_video, verdict


def make_info(width=1080, height=1920, duration="42.5", codec="h264", audio=True):
    streams = [
        {
            "codec_type": "video",
            "codec_name": codec,
            "width": width,
            "height": height,
            "avg_frame_rate": "30/1",
            "duration": duration,
        }
    ]
    if audio:
        streams.append(
            {
                "codec_type": "audio",
                "codec_name": "aac",
                "sample_rate": "48000",
                "channels": 2,
            }
        )
    return {"streams": streams, "format": {"duration": duration}}


def statuses(checks):
    return {c["name"]: c["status"] for c in checks}


class CheckVideoTests(unittest.TestCase):
    def test_good_vertical_video_passes(self):
        checks = check_video(make_info(), file_size_bytes=10 * 1024 * 1024)
        self.assertTrue(all(c["status"] == PASS for c in checks))
        self.assertEqual(verdict(checks), ("READY", 0))

    def test_landscape_video_fails_aspect_ratio(self):
        checks = check_video(make_info(width=1920, height=1080), file_size_bytes=1024)
        self.assertEqual(statuses(checks)["aspect ratio"], FAIL)
        self.assertEqual(verdict(checks)[0], "NOT READY")

    def test_missing_audio_is_a_warning_not_a_failure(self):
        checks = check_video(make_info(audio=False), file_size_bytes=1024)
        self.assertEqual(statuses(checks)["audio"], WARN)
        self.assertEqual(verdict(checks), ("READY WITH WARNINGS", 1))

    def test_long_video_warns(self):
        checks = check_video(make_info(duration="240"), file_size_bytes=1024)
        self.assertEqual(statuses(checks)["duration"], WARN)

    def test_no_video_stream_fails(self):
        checks = check_video({"streams": [], "format": {}}, file_size_bytes=0)
        self.assertEqual(checks[0]["status"], FAIL)


if __name__ == "__main__":
    unittest.main()
