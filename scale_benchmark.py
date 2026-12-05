"""Measure retrieval as a deterministic synthetic WAV catalog grows."""

import argparse
import gc
import platform
import sqlite3
import statistics
import tempfile
import time
import tracemalloc
from contextlib import closing
from pathlib import Path

from examples import TRACKS, excerpt, tune
from fingerprint import HOP, RATE, add, connect, identify


TRACK_SECONDS = 4
MIB = 1024 ** 2


def fixed_queries():
    queries = []
    for (label, seed), start in zip(TRACKS.items(), (2837, 8037, 13913)):
        audio = tune(seed, duration=TRACK_SECONDS)
        clip = excerpt(audio, start, noise=0.10, seed=seed)
        queries.append((label, start / RATE, clip))
    for seed in (94, 118):
        queries.append((None, None, tune(seed, duration=2)))
    return queries


def measure(db, queries, repeats):
    # One complete untimed warm-up also measures label and offset accuracy.
    known_correct = unknown_correct = 0
    for label, offset, clip in queries:
        result = identify(db, clip)
        if label is None:
            unknown_correct += result is None
        elif result and result[0] == label and abs(result[1] - offset) <= HOP / RATE:
            known_correct += 1

    elapsed = []
    for _ in range(repeats):
        for _, _, clip in queries:
            start = time.perf_counter()
            identify(db, clip)
            elapsed.append((time.perf_counter() - start) * 1000)

    peak = 0
    for _, _, clip in queries:
        gc.collect()
        tracemalloc.start()
        try:
            identify(db, clip)
            peak = max(peak, tracemalloc.get_traced_memory()[1])
        finally:
            tracemalloc.stop()
    return known_correct, unknown_correct, statistics.median(elapsed), peak


def run(sizes, repeats):
    queries = fixed_queries()
    known_count = sum(label is not None for label, _, _ in queries)
    print(f"Python {platform.python_version()} | {platform.system()} {platform.machine()} "
          f"| SQLite {sqlite3.sqlite_version}")
    print(f"Nested catalogs of {TRACK_SECONDS}-second seeded tunes, same five 2-second queries each time.")
    print("Three noisy known clips must match their label and start within one 16 ms hop; "
          "two unfamiliar tunes must be rejected.")
    print(f"Latency: median across {len(queries) * repeats} warm, untraced identify calls per size.")
    print("Memory: largest per-query peak of traced Python allocations in a separate pass; "
          "excludes prebuilt clips, SQLite native memory, and OS caches.")
    print("Index: SQLite file size including indexes, in MiB.")
    print()
    print(f"{'tracks':>6} {'landmarks':>10} {'index MiB':>10} {'known':>7} {'unknown':>8} "
          f"{'median ms':>11} {'peak MiB':>10}", flush=True)
    base_tracks = list(TRACKS.items())
    previous_size = landmark_count = 0
    all_correct = True
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "catalog.db"
        with closing(connect(path, create=True)) as db:
            for size in sizes:
                for i in range(previous_size, size):
                    label, seed = base_tracks[i] if i < len(base_tracks) else (f"extra-{i}", f"scale-{i}")
                    landmark_count += add(db, label, tune(seed, duration=TRACK_SECONDS))
                known, unknown, median_ms, peak = measure(db, queries, repeats)
                if known != known_count or unknown != len(queries) - known_count:
                    all_correct = False
                print(f"{size:6} {landmark_count:10} {path.stat().st_size / MIB:10.3f} "
                      f"{known:5}/{known_count} {unknown:6}/{len(queries) - known_count} "
                      f"{median_ms:11.2f} {peak / MIB:10.3f}", flush=True)
                previous_size = size
    return all_correct


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[3, 8, 16],
                        help="increasing catalog sizes starting at 3 or more (default: 3 8 16)")
    parser.add_argument("--repeats", type=int, default=2,
                        help="timed repetitions of all five queries per size (default: 2)")
    args = parser.parse_args()
    if min(args.sizes) < len(TRACKS) or args.sizes != sorted(set(args.sizes)):
        parser.error("sizes must be strictly increasing and at least 3")
    if args.repeats < 1:
        parser.error("repeats must be positive")
    raise SystemExit(0 if run(args.sizes, args.repeats) else 1)
