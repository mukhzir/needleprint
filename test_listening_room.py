"""Verify the playback comparison in the shipped listening room."""

import json
import unittest
from contextlib import closing
from pathlib import Path

from build_listening_room import summarize
from examples import tune
from fingerprint import add, connect, identify, load_wav
from stress_benchmark import CONDITIONS, START_SAMPLES


class DriftComparisonTests(unittest.TestCase):
    def test_separate_denominators_and_condition_boundaries(self):
        cases = [
            {"condition": "clean", "expected_label": "a", "outcome": outcome}
            for outcome in ("located", "wrong_track", "wrong_offset", "miss")
        ]
        cases += [
            {"condition": "clean", "expected_label": None, "outcome": outcome}
            for outcome in ("rejected", "false_accept")
        ]
        cases.append({"condition": "echo-80ms", "expected_label": "a", "outcome": "miss"})
        counts = summarize(cases)
        self.assertEqual(counts["clean"], {"located": 1, "known": 4,
                                           "rejected": 1, "unfamiliar": 2})
        self.assertEqual(counts["echo-80ms"]["known"], 1)
        self.assertEqual(counts["echo-80ms"]["located"], 0)

    def test_both_results_come_from_the_playable_files(self):
        docs = Path(__file__).resolve().parent / "docs"
        script = (docs / "cases.js").read_text(encoding="utf-8")
        data = json.loads(script.removeprefix("const LISTENING_ROOM = ").strip().removesuffix(";"))
        experiment = data["drift"]
        self.assertEqual([t["condition"] for t in experiment["trials"]], list(CONDITIONS))
        with closing(connect(":memory:", create=True)) as db:
            add(db, experiment["label"], load_wav(docs / experiment["source"]))
            for seed in range(4101, 4104):
                add(db, f"tune-{seed}", tune(seed, duration=6))
            for trial in experiment["trials"]:
                clip = load_wav(docs / trial["file"])
                for mode in ("default", "speed"):
                    with self.subTest(condition=trial["condition"], mode=mode):
                        result = trial[mode]
                        match = identify(db, clip, search_speed=(mode == "speed"))
                        expected = match[:2] if match else (None, None)
                        self.assertEqual((result["label"], result["seconds"]), expected)
                        counts = result["benchmark"]
                        for key in ("known", "unfamiliar"):
                            self.assertEqual(counts[key], 4 * len(START_SAMPLES))
                        self.assertTrue(0 <= counts["located"] <= counts["known"])
                        self.assertTrue(0 <= counts["rejected"] <= counts["unfamiliar"])
