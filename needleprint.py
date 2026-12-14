"""Identify a short audio clip or scan a longer WAV against a local collection."""

import argparse
import json
import sqlite3
import sys
import wave
from contextlib import closing

from cues import scan
from examples import benchmark, demo
from fingerprint import connect, identify, load_wav
from streaming import add_wav


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("benchmark", help="measure matches, rejections and offset accuracy")
    commands.add_parser("demo", help="write three recordings, a noisy query and a demo mix").add_argument("folder")
    index = commands.add_parser("add", help="index a WAV, replacing any entry with the same label")
    index.add_argument("database")
    index.add_argument("label")
    index.add_argument("wav")
    search = commands.add_parser("find", help="identify a clip and locate it in a recording")
    search.add_argument("database")
    search.add_argument("wav")
    search.add_argument("--search-speed", action="store_true",
                        help="try 98%% to 102%% playback speed in 1%% steps")
    cue_sheet = commands.add_parser("scan", help="report consecutive matches and gaps across a WAV")
    cue_sheet.add_argument("database")
    cue_sheet.add_argument("wav")
    cue_sheet.add_argument("--json", action="store_true", help="emit a JSON array instead of a table")
    args = parser.parse_args()
    if args.command == "demo":
        demo(args.folder)
        print(f"Wrote three recordings, query.wav and mix.wav to {args.folder}")
        return 0
    if args.command == "benchmark":
        return 0 if benchmark() else 1
    if args.command == "scan":
        with closing(connect(args.database, create=False)) as db:
            rows = scan(db, args.wav)
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            print("First probe (s)  Last probe (s)  Windows  First ref (s)  Recording")
            for row in rows:
                ref = row["first_reference_s"]
                position = "-" if ref is None else f"{ref:.3f}"
                label = "Unmatched" if row["label"] is None else row["label"]
                print(f"{row['first_probe_s']:>15}  {row['last_probe_s']:>14}  "
                      f"{row['windows']:>7}  {position:>13}  {label}")
        return 0
    if args.command == "add":
        with closing(connect(args.database, create=True)) as db:
            count = add_wav(db, args.label, args.wav)
        print(f"Indexed {args.label} with {count} landmarks")
        return 0
    signal = load_wav(args.wav)
    with closing(connect(args.database, create=False)) as db:
        match = identify(db, signal, search_speed=args.search_speed)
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
