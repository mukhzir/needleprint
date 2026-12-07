import unittest

from fingerprint import HOP, RATE
from stress_benchmark import CLIP_SAMPLES, CONDITIONS, classify, render_query


class StressBenchmarkTests(unittest.TestCase):
    def test_renderers_keep_query_duration_and_source_origin(self):
        signal = [i / RATE for i in range(4 * RATE)]
        for condition in CONDITIONS:
            with self.subTest(condition=condition):
                query = render_query(signal, 800, condition)
                self.assertEqual(len(query), CLIP_SAMPLES)
                if condition.startswith("speed-"):
                    speed = float(condition[6:-1])
                    self.assertEqual(query[0], signal[800])
                    self.assertAlmostEqual(query[-1], (800 + (CLIP_SAMPLES - 1) * speed) / RATE)
        self.assertEqual(render_query(signal, 800, "clean"), signal[800:800 + CLIP_SAMPLES])
        self.assertEqual(max(render_query(signal, 800, "clip-at-0.15")), 0.15)

    def test_echo_is_one_delayed_copy_and_includes_preceding_source_audio(self):
        signal = [0.0] * (3 * RATE)
        signal[600] = 1.0
        query = render_query(signal, 600, "echo-80ms")
        self.assertAlmostEqual(query[0], 2 / 3)
        self.assertAlmostEqual(query[640], 1 / 3)
        self.assertEqual(sum(x != 0 for x in query), 2)
        self.assertAlmostEqual(render_query(signal, 1000, "echo-80ms")[240], 1 / 3)

    def test_scoring_separates_time_errors_misses_and_unfamiliar_tracks(self):
        hit = ("a", 1.0, 5, 10)
        self.assertEqual(classify("a", RATE + HOP, hit), "located")
        self.assertEqual(classify("a", RATE + HOP + 1, hit), "wrong_offset")
        self.assertEqual(classify("b", RATE, hit), "wrong_track")
        self.assertEqual(classify("b", RATE, None), "miss")
        self.assertEqual(classify(None, RATE, hit), "false_accept")
        self.assertEqual(classify(None, RATE, None), "rejected")
