import tempfile
import unittest
import wave
from contextlib import closing
from pathlib import Path
from struct import pack

from examples import excerpt, tune
from fingerprint import RATE, add, connect, identify, load_wav


class FingerprintTests(unittest.TestCase):
    def test_unaligned_excerpt_finds_time_and_survives_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "library.db"
            audio = tune(425, 5)
            with closing(connect(path, create=True)) as db:
                add(db, "first", audio)
            with closing(connect(path, create=False)) as db:
                clip = excerpt(audio, 8037, 0.1, 451)
                label, offset, _, _ = identify(db, clip)
                self.assertEqual(label, "first")
                self.assertAlmostEqual(offset, 8037 / RATE, delta=0.025)
                add(db, "duplicate", audio)
                self.assertIsNone(identify(db, clip))

    def test_replacement_drops_old_landmarks_and_rejects_empty_input(self):
        with closing(connect(":memory:", create=True)) as db:
            original = tune(15, 3)
            count = add(db, "track", original)
            with self.assertRaises(ValueError):
                add(db, "track", [0.0] * RATE)
            self.assertEqual(count, db.execute("SELECT COUNT(*) FROM marks").fetchone()[0])
            replacement = tune(243, 4)
            new_count = add(db, "track", replacement)
            self.assertEqual(new_count, db.execute("SELECT COUNT(*) FROM marks").fetchone()[0])
            self.assertIsNone(identify(db, original))
            self.assertIsNone(identify(db, [0.0] * RATE))
            self.assertEqual(identify(db, replacement)[0], "track")

    def test_stereo_input_and_rate_conversion(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "short.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setparams((2, 2, 16000, 0, "NONE", "not compressed"))
                wav.writeframes(pack("<8h", 8192, 0, 8192, 0, 4096, 4096, 4096, 4096))
            self.assertEqual(load_wav(path), [0.125, 0.125])


if __name__ == "__main__":
    unittest.main()
