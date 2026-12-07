"""Generate the listening room audio, its answers, and the mix cue sheet."""

import json
import tempfile
from contextlib import closing
from pathlib import Path

from cues import scan
from examples import TRACKS, demo_mix, excerpt, tune, wav_file
from fingerprint import HOP, RATE, add, connect, identify, load_wav


# Fixed, deliberately off-grid starting samples. Clue order differs from the library.
CLUES = [
    ("A", "night-ferry", 19237, 0.08, 601),
    ("B", "copper-wire", 39413, 0.10, 602),
    ("C", "paper-moon", 12829, 0.12, 603),
]


def build(stage):
    (stage / "audio").mkdir()
    tracks, cases, recordings = [], [], {}
    originals = {label: tune(seed) for label, seed in TRACKS.items()}
    with closing(connect(":memory:", create=True)) as db:
        for label, audio in originals.items():
            filename = f"audio/{label}.wav"
            wav_file(stage / filename, audio)
            recordings[label] = load_wav(stage / filename)
            add(db, label, recordings[label])
            tracks.append({"id": label, "title": label.replace("-", " ").title(), "file": filename})

        for clue, label, start, noise, seed in CLUES:
            filename = f"audio/clue-{clue.lower()}.wav"
            wav_file(stage / filename, excerpt(recordings[label], start, noise, seed))
            match = identify(db, load_wav(stage / filename))
            if match is None or match[0] != label or abs(match[1] - start / RATE) > HOP / RATE:
                raise ValueError(f"Clue {clue} failed to match its recording and start time: {match}")
            track, seconds, votes, frames = match
            cases.append({"id": clue, "file": filename, "track": track, "seconds": seconds,
                          "votes": votes, "frames": frames})
        mix_file = "audio/mix.wav"
        wav_file(stage / mix_file, demo_mix(originals))
        probes = scan(db, stage / mix_file)
        if [row["label"] for row in probes] != ["copper-wire", None, "paper-moon"]:
            raise ValueError(f"Demo mix produced unexpected cue groups: {probes}")
    key = json.dumps({"tracks": tracks, "cases": cases, "mix": {"file": mix_file, "probes": probes}}, indent=2)
    (stage / "cases.js").write_bytes(f"const LISTENING_ROOM = {key};\n".encode("utf-8"))


def main():
    docs = Path(__file__).resolve().parent / "docs"
    docs.mkdir(exist_ok=True)
    # Build and verify in isolation before replacing any previous assets.
    with tempfile.TemporaryDirectory(dir=docs) as folder:
        stage = Path(folder)
        build(stage)
        (docs / "audio").mkdir(exist_ok=True)
        for path in (stage / "audio").glob("*.wav"):
            path.replace(docs / "audio" / path.name)
        (stage / "cases.js").replace(docs / "cases.js")
    print("Generated reference tracks, verified clues and the mix cue sheet in docs.")


if __name__ == "__main__":
    main()
