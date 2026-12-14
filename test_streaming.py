import io
import tempfile
import unittest
import wave
from contextlib import closing, redirect_stdout
from pathlib import Path
from struct import pack
from unittest.mock import patch

from examples import tune, wav_file
from fingerprint import (HOP, RATE, WINDOW, add, connect, landmarks,
                         landmarks_from_peaks, load_wav)
from needleprint import main
from streaming import add_wav, wav_landmarks


class StreamingIndexTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.wav = Path(folder.name) / "track.wav"

    def test_lookahead_matches_full_pairing_including_sparse_tail(self):
        peaks = [[i, i + 1] if i % 4 else [] for i in range(35)]
        expected = [
            ((first << 12) | (second << 4) | gap, frame)
            for frame, anchors in enumerate(peaks)
            for gap in (3, 7, 13) if frame + gap < len(peaks)
            for first in anchors for second in peaks[frame + gap]
        ]
        self.assertEqual(list(landmarks_from_peaks(iter(peaks))), expected)

    def test_cli_writes_landmarks_before_reading_the_next_block(self):
        wav_file(self.wav, tune(17, duration=3)[:2 * RATE + 37])
        reads = []
        read_frames = wave.Wave_read.readframes

        with closing(connect(":memory:", create=True)) as db:
            def observe(wav, count):
                rows, = db.execute("SELECT COUNT(*) FROM marks").fetchone()
                reads.append((count, rows))
                return read_frames(wav, count)

            args = ["needleprint.py", "add", "library.db", "track", str(self.wav)]
            with patch.object(wave.Wave_read, "readframes", observe), \
                    patch("needleprint.connect", return_value=db), \
                    patch("sys.argv", args), redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(), 0)
        self.assertIn("Indexed track", output.getvalue())
        self.assertEqual([count for count, _ in reads], [RATE, RATE, 37])
        self.assertEqual(reads[0][1], 0)
        self.assertGreater(reads[1][1], 0)
        self.assertGreater(reads[2][1], reads[1][1])

    def test_chunk_boundaries_and_short_final_windows_match_in_memory(self):
        signal = tune(17, duration=3)
        # A 16 ms hop does not divide one second. The last partial analysis
        # window and the shorter landmark lookaheads must survive chunk seams.
        for length in (0, WINDOW - 1, WINDOW + 3 * HOP, RATE - 1, RATE,
                       RATE + 1, 2 * RATE + WINDOW - 1, 2 * RATE + WINDOW):
            with self.subTest(sample_count=length):
                wav_file(self.wav, signal[:length])
                expected = list(landmarks(load_wav(self.wav)))
                self.assertEqual(list(wav_landmarks(self.wav)), expected)

    def test_resampling_and_stereo_landmarks_match_in_memory(self):
        left = tune(19, duration=4)
        right = tune(41, duration=4)
        for rate, channels in ((11025, 1), (11025, 2), (44100, 2), (16000, 1)):
            with self.subTest(rate=rate, channels=channels):
                frames = bytearray()
                for i in range(3 * rate + 39):
                    j = i * RATE // rate
                    frames.extend(pack("<h", round(left[j] * 25000)))
                    if channels == 2:
                        frames.extend(pack("<h", round(right[j] * 25000)))
                with wave.open(str(self.wav), "wb") as wav:
                    wav.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
                    wav.writeframes(frames)
                expected = list(landmarks(load_wav(self.wav)))
                self.assertTrue(expected)
                self.assertEqual(list(wav_landmarks(self.wav)), expected)

    def test_successful_replacement_matches_in_memory_index(self):
        with closing(connect(":memory:", create=True)) as reference, \
                closing(connect(":memory:", create=True)) as db:
            for seed in (17, 41):
                wav_file(self.wav, tune(seed, duration=3))
                expected = add(reference, "track", load_wav(self.wav))
                self.assertEqual(add_wav(db, "track", self.wav), expected)
                self.assertEqual(self.snapshot(db), self.snapshot(reference))

    def test_truncated_wav_rolls_back_new_track_and_failed_replacement(self):
        wav_file(self.wav, tune(17, duration=5))
        with self.wav.open("r+b") as data:
            data.truncate(self.wav.stat().st_size - 1)
        with self.assertRaises(ValueError):
            list(wav_landmarks(self.wav))
        with closing(connect(":memory:", create=True)) as db:
            add(db, "existing", tune(41, duration=3))
            before = self.snapshot(db)
            for label in ("new", "existing"):
                with self.subTest(label=label):
                    with self.assertRaises(ValueError):
                        add_wav(db, label, self.wav)
                    self.assertEqual(self.snapshot(db), before)

    def test_inaudible_replacement_keeps_existing_landmarks(self):
        wav_file(self.wav, [0.0] * RATE)
        with closing(connect(":memory:", create=True)) as db:
            add(db, "track", tune(73, duration=2))
            before = self.snapshot(db)
            with self.assertRaises(ValueError):
                add_wav(db, "track", self.wav)
            self.assertEqual(self.snapshot(db), before)

    @staticmethod
    def snapshot(db):
        return (db.execute("SELECT id, label FROM tracks ORDER BY id").fetchall(),
                db.execute("SELECT track, key, frame FROM marks ORDER BY track, key, frame").fetchall())


if __name__ == "__main__":
    unittest.main()
