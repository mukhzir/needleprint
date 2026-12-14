"""Offset scoring on exact landmark fixtures, independent of audio extraction."""

import unittest
from unittest.mock import patch

from fingerprint import HOP, RATE, connect, identify


class OffsetVotingTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:", create=True)
        self.addCleanup(self.db.close)
        self.db.execute("INSERT INTO tracks(id, label) VALUES (1, 'recording')")
        self.query = [(2 * frame + peak, frame) for frame in range(16) for peak in (0, 1)]

    def index_at(self, marks, offset):
        self.db.executemany("INSERT INTO marks(key, track, frame) VALUES (?, 1, ?)",
                            ((key, frame + offset) for key, frame in marks))

    def match(self):
        with patch("fingerprint.landmarks", return_value=iter(self.query)):
            return identify(self.db, [])

    def test_many_landmarks_in_eleven_frames_do_not_meet_twelve_frame_minimum(self):
        self.index_at(self.query[:22], 3)
        self.assertIsNone(self.match())
        self.index_at(self.query[22:23], 3)
        self.assertEqual(self.match(), ("recording", 3 * HOP / RATE, 12, 16))

    def test_equal_hit_counts_prefer_more_distinct_frames(self):
        self.index_at(self.query[:24], 3)  # 24 hits across 12 frames.
        wider = self.query[:22] + [self.query[22], self.query[24]]
        self.index_at(wider, 4)  # 24 hits across 13 frames.
        self.assertEqual(self.match(), ("recording", 4 * HOP / RATE, 13, 16))

    def test_equally_supported_offsets_choose_the_earliest(self):
        self.index_at(self.query, 5)
        self.index_at(self.query, 4)
        self.assertEqual(self.match(), ("recording", 4 * HOP / RATE, 16, 16))

    def test_speed_search_compares_fractions_of_each_query_at_the_margin(self):
        # 100/100 beats 115/125 by exactly eight percentage points.
        # One more matching landmark on the other recording closes the gap.
        first = [(i, i) for i in range(100)]
        second = [(i + 100, i) for i in range(125)]
        self.index_at(first, 0)
        self.db.execute("INSERT INTO tracks(id, label) VALUES (2, 'other')")
        self.db.executemany("INSERT INTO marks VALUES (?, 2, ?)", second[:115])

        def search():
            with patch("fingerprint.landmarks", side_effect=[first, second, [], [], []]):
                return identify(self.db, [], search_speed=True)

        self.assertEqual(search(), ("recording", 0.0, 100, 100))
        self.db.execute("INSERT INTO marks VALUES (?, 2, ?)", second[115])
        self.assertIsNone(search())

    def test_repeated_hashes_in_separate_query_frames_count_separately(self):
        self.query = [(frame % 8, frame) for frame in range(24)]
        self.index_at(self.query, 6)
        self.assertEqual(self.match(), ("recording", 6 * HOP / RATE, 24, 24))

    def test_landmarks_across_sql_batches_credit_each_frame_once(self):
        self.query = [(frame * 8 + peak, frame) for frame in range(50) for peak in range(8)]
        # The next twenty frames each contain a key from both SQL batches.
        self.query.extend((key, frame) for frame in range(50, 70) for key in (0, 350 + frame))
        self.query.extend((350 + frame, frame) for frame in range(70, 75))
        self.index_at(self.query, 7)
        # Same frame coverage at an earlier offset, but one fewer landmark hit.
        self.index_at([mark for mark in self.query if mark != (400, 50)], 4)
        self.assertEqual(self.match(), ("recording", 7 * HOP / RATE, 75, 75))


if __name__ == "__main__":
    unittest.main()
