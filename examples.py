"""Original synthesized recordings and a reproducible retrieval benchmark."""

import math
import random
import struct
import wave
from contextlib import closing
from pathlib import Path

from fingerprint import RATE, add, connect, identify

TRACKS = {"copper-wire": 17, "paper-moon": 41, "night-ferry": 73}


def tune(seed, duration=8):
    rng = random.Random(seed)
    notes = [180, 219, 250, 292, 328, 371, 426, 486, 539, 610, 691, 751]
    result = []
    while len(result) < duration * RATE:
        lead, bass = rng.choice(notes), rng.choice(notes[:7])
        length = rng.choice([1200, 1480, 1870, 2160])
        for i in range(length):
            t = i / RATE
            env = min(1, i / 100, (length - i) / 180)
            tone = (0.35 * math.sin(2 * math.pi * lead * t)
                    + 0.20 * math.sin(2 * math.pi * bass * t)
                    + 0.10 * math.sin(4 * math.pi * lead * t))
            result.append(env * tone)
    return result[:duration * RATE]


def wav_file(path, signal):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(struct.pack("<h", round(max(-1, min(1, x)) * 32767)) for x in signal))


def excerpt(signal, start, noise, seed):
    rng = random.Random(seed)
    return [0.7 * value + rng.uniform(-noise, noise) for value in signal[start:start + 2 * RATE]]


def demo(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    outputs = [folder / (name + ".wav") for name in TRACKS] + [folder / "query.wav"]
    if any(path.exists() for path in outputs):
        raise ValueError("Choose a folder without existing demo WAV files")
    for (name, seed), path in zip(TRACKS.items(), outputs):
        wav_file(path, tune(seed))
    wav_file(outputs[-1], excerpt(tune(TRACKS["paper-moon"]), 19237, 0.10, 2026))


def benchmark():
    with closing(connect(":memory:", create=True)) as db:
        library = {label: tune(seed) for label, seed in TRACKS.items()}
        for label, audio in library.items():
            add(db, label, audio)
        correct, total, rejected = 0, 0, 0
        worst = 0.0
        for label, audio in library.items():
            for start in (2837, 19237, 39413):
                for noise in (0.0, 0.10):
                    total += 1
                    match = identify(db, excerpt(audio, start, noise, start))
                    if match and match[0] == label:
                        correct += 1
                        worst = max(worst, abs(match[1] - start / RATE))
        for seed in (94, 118, 123, *range(2000, 2024)):
            rejected += identify(db, tune(seed, duration=2)) is None
        print(f"Known clips identified: {correct}/{total}")
        print(f"Unindexed clips rejected: {rejected}/27")
        print(f"Largest offset error among correct matches: {worst * 1000:.1f} ms")
        return correct == total and rejected == 27 and worst < 0.05
