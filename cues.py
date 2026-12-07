"""Build a cue sheet from overlapping two-second probes of a WAV."""

import wave

from fingerprint import HOP, RATE, identify, read_wav_frames


def _probes(path):
    with wave.open(str(path), "rb") as wav:
        total, rate = wav.getnframes(), wav.getframerate()
        window = read_wav_frames(wav, min(total, 2 * rate))
        if total < 2 * rate:
            raise ValueError("A scan needs at least two seconds of audio")
        yield 0, window
        seconds, tail = divmod(total, rate)
        for start in range(1, seconds - 1):
            # Whole source seconds resample onto exact analysis-second boundaries.
            window = window[RATE:] + read_wav_frames(wav, rate)
            yield start, window
        if tail:
            # Even an unanalyzed fractional tail must match the declared WAV length.
            read_wav_frames(wav, tail)


def _continues(cue, label, reference, start):
    if cue["label"] != label:
        return False
    if label is None:
        return True
    elapsed = start - cue["first_probe_s"]
    expected = round(cue["first_reference_s"] * RATE) + elapsed * RATE
    return abs(round(reference * RATE) - expected) <= 2 * HOP


def scan(db, wav_path):
    """Group matching probes by track and timing. Positions refer to probe starts."""
    cues = []
    for start, window in _probes(wav_path):
        match = identify(db, window)
        label, reference = match[:2] if match else (None, None)
        if cues and _continues(cues[-1], label, reference, start):
            cues[-1]["last_probe_s"] = start
            cues[-1]["windows"] += 1
        else:
            cues.append({"label": label, "first_probe_s": start, "last_probe_s": start,
                         "first_reference_s": reference, "windows": 1})
    return cues
