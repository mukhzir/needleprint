"""Measure two-second audio retrieval under fixed changes to the query signal."""

import argparse
import json
from collections import Counter
from contextlib import closing

from examples import tune
from fingerprint import HOP, RATE, add, connect, identify


START_SAMPLES = (3027, 14727, 28397)
CLIP_SAMPLES = 2 * RATE
CONDITIONS = (
    "clean", "echo-80ms", "clip-at-0.15",
    "speed-0.98x", "speed-0.99x", "speed-1.01x", "speed-1.02x",
)


def render_query(audio, start, condition):
    """Every query has the same output duration and starts at the same source sample."""
    if condition.startswith("speed-"):
        speed = float(condition[len("speed-"):-1])
        query = []
        for i in range(CLIP_SAMPLES):
            position = start + i * speed
            left = int(position)
            fraction = position - left
            query.append(audio[left] + fraction * (audio[left + 1] - audio[left]))
        return query
    if condition == "echo-80ms":
        delay = 80 * RATE // 1000
        return [(audio[i] + (0.5 * audio[i - delay] if i >= delay else 0)) / 1.5
                for i in range(start, start + CLIP_SAMPLES)]
    clip = audio[start:start + CLIP_SAMPLES]
    if condition == "clip-at-0.15":
        return [max(-0.15, min(0.15, sample)) for sample in clip]
    if condition == "clean":
        return clip
    raise ValueError(f"Unknown condition: {condition}")


def classify(expected_label, start, match):
    if expected_label is None:
        return "rejected" if match is None else "false_accept"
    if match is None:
        return "miss"
    if match[0] != expected_label:
        return "wrong_track"
    return "located" if abs(round(match[1] * RATE) - start) <= HOP else "wrong_offset"


def run(*, search_speed=False):
    cases = []
    with closing(connect(":memory:", create=True)) as db:
        recordings = []
        for seed in range(4100, 4108):
            audio = tune(seed, duration=6)
            label = f"tune-{seed}" if seed < 4104 else None
            if label is not None:
                add(db, label, audio)
            recordings.append((seed, label, audio))
        for condition in CONDITIONS:
            for seed, label, audio in recordings:
                for start in START_SAMPLES:
                    query = render_query(audio, start, condition)
                    match = identify(db, query, search_speed=search_speed)
                    cases.append({
                        "condition": condition, "seed": seed, "expected_label": label,
                        "start_sample": start, "found_label": match[0] if match else None,
                        "found_seconds": match[1] if match else None,
                        "outcome": classify(label, start, match),
                    })
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print all individual query outcomes")
    parser.add_argument("--search-speed", action="store_true",
                        help="try 98%% to 102%% playback speed in 1%% steps")
    args = parser.parse_args()
    cases = run(search_speed=args.search_speed)
    if args.json:
        print(json.dumps(cases, indent=2))
    else:
        if args.search_speed:
            print("Searching playback speeds from 98% to 102% in 1% steps.")
        print("12 indexed clips and 12 unfamiliar clips per condition. Offset tolerance: 16 ms.")
        print(f"{'condition':<16} {'located':>7} {'off-time':>8} {'wrong ID':>8} {'miss':>5} "
              f"{'rejected':>9} {'false ID':>8}")
        for condition in CONDITIONS:
            counts = Counter(row["outcome"] for row in cases if row["condition"] == condition)
            print(f"{condition:<16} {counts['located']:7} {counts['wrong_offset']:8} "
                  f"{counts['wrong_track']:8} {counts['miss']:5} "
                  f"{counts['rejected']:9} {counts['false_accept']:8}")


if __name__ == "__main__":
    main()
