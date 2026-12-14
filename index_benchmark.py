"""Compare the memory needed to index the same WAV in memory and in blocks."""

import argparse
import gc
import platform
import sqlite3
import tempfile
import tracemalloc
from contextlib import closing
from itertools import zip_longest
from pathlib import Path

from examples import tune, wav_file
from fingerprint import add, connect, load_wav
from streaming import add_wav


def measure(index, db, path):
    gc.collect()
    tracemalloc.start()
    try:
        count = index(db, "track", path)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return count, peak / 1024 ** 2


def whole_file(db, label, path):
    return add(db, label, load_wav(path))


def compare(folder, seconds):
    path = folder / "track.wav"
    wav_file(path, tune(17, duration=seconds))
    with closing(connect(folder / "whole.db", create=True)) as whole, \
            closing(connect(folder / "stream.db", create=True)) as stream:
        expected, whole_peak = measure(whole_file, whole, path)
        count, stream_peak = measure(add_wav, stream, path)
        # Check every row in emission order, outside both allocation measurements.
        sql = "SELECT key, track, frame FROM marks ORDER BY rowid"
        pairs = zip_longest(whole.execute(sql), stream.execute(sql))
        if count != expected or any(a != b for a, b in pairs):
            raise RuntimeError(f"Indexes differ for the {seconds}-second recording")
        print(f"{seconds:7} {count:10} {whole_peak:12.3f} {stream_peak:12.3f}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", nargs="+", type=int, default=[4, 16, 64],
                        help="lengths of the seeded mono recording (default: 4 16 64)")
    args = parser.parse_args()
    if min(args.seconds) < 1:
        parser.error("durations must be positive")
    print(f"Python {platform.python_version()} | {platform.system()} {platform.machine()} "
          f"| SQLite {sqlite3.sqlite_version}")
    print("Peak Python allocations during decoding and indexing, in MiB.")
    print("Excludes fixture generation, native SQLite memory and OS caches.")
    print("seconds  landmarks    whole MiB   stream MiB")
    for duration in args.seconds:
        with tempfile.TemporaryDirectory() as directory:
            compare(Path(directory), duration)
