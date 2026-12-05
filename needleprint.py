"""Search a local collection of WAV recordings using a short clip."""

import argparse
import sqlite3
import sys
import wave
from contextlib import closing

from examples import benchmark, demo
from fingerprint import add, connect, identify, load_wav


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("benchmark", help="measure matches, rejections and offset accuracy")
    commands.add_parser("demo", help="write three original recordings and a noisy query").add_argument("folder")
    index = commands.add_parser("add", help="index a WAV, replacing any entry with the same label")
    index.add_argument("database")
    index.add_argument("label")
    index.add_argument("wav")
    search = commands.add_parser("find", help="identify a clip and locate it in a recording")
    search.add_argument("database")
    search.add_argument("wav")
    args = parser.parse_args()
    if args.command == "demo":
        demo(args.folder)
        print(f"Wrote four WAV files to {args.folder}")
        return 0
    if args.command == "benchmark":
        return 0 if benchmark() else 1
    signal = load_wav(args.wav)
    with closing(connect(args.database, create=args.command == "add")) as db:
        if args.command == "add":
            count = add(db, args.label, signal)
            print(f"Indexed {args.label} with {count} landmarks")
            return 0
        match = identify(db, signal)
    if not match:
        print("No confident match")
        return 1
    label, seconds, votes, total = match
    print(f"{label} at {seconds:.3f} s ({votes}/{total} query frames aligned)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, EOFError, ValueError, sqlite3.Error, wave.Error) as error:
        print(f"Needleprint: {error}", file=sys.stderr)
        sys.exit(2)
