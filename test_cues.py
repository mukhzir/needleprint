import tempfile
import unittest
import wave
from contextlib import closing
from pathlib import Path
from struct import pack
from unittest.mock import patch

from cues import scan
from examples import tune, wav_file
from fingerprint import HOP, RATE, add, connect, load_wav


class CueTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "mix.wav"

    def test_known_excerpts_and_silence_form_three_runs(self):
        first, last = tune(17), tune(41)
        # Four seconds from each recording, separated by four seconds of silence.
        # Both excerpts start between the original recording's analysis frames.
        a = RATE // 2
        b = 11 * RATE // 8
        mix = first[a:a + 4 * RATE] + [0.0] * (4 * RATE) + last[b:b + 4 * RATE]
        wav_file(self.path, mix)
        with closing(connect(":memory:", create=True)) as db:
            add(db, "first", first)
            add(db, "last", last)
            runs = scan(db, self.path)

        self.assertEqual([run["label"] for run in runs], ["first", None, "last"])
        by_probe = []
        for run in runs:
            self.assertEqual(run["first_probe_s"], len(by_probe))
            self.assertEqual(run["last_probe_s"], len(by_probe) + run["windows"] - 1)
            by_probe.extend([run["label"]] * run["windows"])
        self.assertEqual(len(by_probe), 11)
        # At 3 s and 7 s the windows straddle a transition.
        self.assertEqual(by_probe[:3], ["first"] * 3)
        self.assertEqual(by_probe[4:7], [None] * 3)
        self.assertEqual(by_probe[8:], ["last"] * 3)
        self.assertIsNone(runs[1]["first_reference_s"])
        for run, timeline_start, reference_start in ((runs[0], 0, a), (runs[2], 8, b)):
            expected = reference_start / RATE + run["first_probe_s"] - timeline_start
            self.assertAlmostEqual(run["first_reference_s"], expected, delta=HOP / RATE)

    def test_reference_drift_is_measured_from_the_first_probe_of_each_run(self):
        wav_file(self.path, [0.0] * (8 * RATE))
        # Measured offsets (in hops) drift by 0, 1.5, 2, then 2.5 hops.
        # The fourth match starts a new run despite being close to its neighbor.
        offsets = [8, 72, 135, 198, 650, None, None]
        matches = [("track", offset * HOP / RATE, 95, 100) if offset is not None else None
                   for offset in offsets]
        with patch("cues.identify", side_effect=matches):
            runs = scan(None, self.path)
        self.assertEqual([(r["label"], r["first_probe_s"], r["last_probe_s"], r["windows"])
                          for r in runs], [
            ("track", 0, 2, 3), ("track", 3, 3, 1), ("track", 4, 4, 1), (None, 5, 6, 2)
        ])
        self.assertEqual([r["first_reference_s"] for r in runs],
                         [8 * HOP / RATE, 198 * HOP / RATE, 650 * HOP / RATE, None])

    def test_only_full_two_second_windows_are_queried(self):
        wav_file(self.path, [0.0] * (2 * RATE - 1))
        with self.assertRaises(ValueError):
            scan(None, self.path)
        expected = [{"label": None, "first_probe_s": 0, "last_probe_s": 0,
                     "first_reference_s": None, "windows": 1}]
        for count in (2 * RATE, 3 * RATE - 1):
            with self.subTest(samples=count):
                wav_file(self.path, [0.0] * count)
                with patch("cues.identify", return_value=None) as identify:
                    self.assertEqual(scan(None, self.path), expected)
                    self.assertEqual(identify.call_count, 1)
                    self.assertEqual(len(identify.call_args.args[1]), 2 * RATE)

    def test_stereo_windows_match_whole_file_decoding_at_noninteger_rate_ratio(self):
        rate = 11025
        with wave.open(str(self.path), "wb") as wav:
            wav.setparams((2, 2, rate, 0, "NONE", "not compressed"))
            wav.writeframes(b"".join(pack("<hh", i % 13001, -(i % 2503)) for i in range(3 * rate)))
        decoded = load_wav(self.path)
        with patch("cues.identify", return_value=None) as identify:
            scan(None, self.path)
        self.assertEqual(identify.call_count, 2)
        for start, call in enumerate(identify.call_args_list):
            self.assertEqual(call.args[1], decoded[start * RATE:(start + 2) * RATE])

    def test_truncated_pcm_is_rejected_even_in_the_unscanned_tail(self):
        wav_file(self.path, [0.0] * (3 * RATE + 200))
        with self.path.open("r+b") as data:
            data.truncate(self.path.stat().st_size - 4)
        with patch("cues.identify", return_value=None), self.assertRaises(ValueError):
            scan(None, self.path)


if __name__ == "__main__":
    unittest.main()
