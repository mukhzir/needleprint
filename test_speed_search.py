"""Playback drift, source timing and ambiguity across playback rates."""

import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from examples import tune
from fingerprint import HOP, RATE, _restore_speed, add, connect, identify
from streaming import add_wav
from stress_benchmark import render_query


class SpeedSearchTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:", create=True)
        self.addCleanup(self.db.close)
        self.audio = tune(742, duration=5)
        add(self.db, "original", self.audio)

    def test_recovers_off_frame_start_at_each_rate(self):
        start = 18459
        for speed in ("0.98", "0.985", "0.99", "1.01", "1.015", "1.02"):
            with self.subTest(speed=speed):
                clip = render_query(self.audio, start, f"speed-{speed}x")
                label, seconds, _, _ = identify(self.db, clip, search_speed=True)
                self.assertEqual(label, "original")
                self.assertAlmostEqual(seconds, start / RATE, delta=HOP / RATE)

    def test_two_editions_at_different_speeds_are_ambiguous(self):
        faster = render_query(self.audio, 0, "speed-1.02x")
        add(self.db, "faster edition", faster)
        self.assertEqual(identify(self.db, faster)[0], "faster edition")
        self.assertIsNone(identify(self.db, faster, search_speed=True))

    def test_unfamiliar_and_empty_clips_still_rejected(self):
        for clip in ([], [0.0] * RATE, render_query(tune(743, 4), 500, "speed-0.98x")):
            self.assertIsNone(identify(self.db, clip, search_speed=True))

    def test_interpolation_includes_exact_endpoint_without_padding(self):
        ramp = list(range(101))
        for speed in (98, 102):
            restored = _restore_speed(ramp, speed)
            self.assertEqual(len(restored), speed + 1)
            self.assertEqual(restored[0], 0)
            self.assertAlmostEqual(restored[1], 100 / speed)
            self.assertEqual(restored[-1], 100)
            self.assertLess(_restore_speed(ramp[:-1], speed)[-1], 99)

    def test_cli_recovers_bundled_fast_clip_only_when_requested(self):
        root = Path(__file__).resolve().parent
        audio = root / "docs" / "audio"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            with closing(connect(path, create=True)) as db:
                add_wav(db, "tune-4100", audio / "tune-4100.wav")
            command = [sys.executable, root / "needleprint.py", "find", path,
                       audio / "drift-speed-1.02x.wav"]
            default = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(default.returncode, 1, default.stderr)
            self.assertEqual(default.stdout.strip(), "No confident match")
            result = subprocess.run(command + ["--search-speed"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("tune-4100 at 0.384 s", result.stdout)
