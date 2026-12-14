"""Extract landmarks from a WAV while keeping only a short span of audio in memory."""

import wave
from contextlib import closing

from fingerprint import (HOP, WINDOW, index_landmarks, landmarks_from_peaks,
                         read_wav_frames, spectral_peaks)


def _wav_peaks(wav):
    remaining = wav.getnframes()
    samples = []
    while True:
        # One source second maps to exactly one analysis second, even at 44.1 kHz.
        count = min(remaining, wav.getframerate())
        samples.extend(read_wav_frames(wav, count))
        starts = range(0, len(samples) - WINDOW + 1, HOP)
        for start in starts:
            yield spectral_peaks(samples, start)
        remaining -= count
        if remaining == 0:
            return
        # The next analysis frame can straddle the boundary between WAV reads.
        samples = samples[len(starts) * HOP:]


def wav_landmarks(path):
    """Yield the same (key, frame) pairs as landmark extraction on the decoded WAV."""
    with wave.open(str(path), "rb") as wav:
        yield from landmarks_from_peaks(_wav_peaks(wav))


def add_wav(db, label, path):
    """Index a WAV without buffering the whole recording or its landmarks."""
    with closing(wav_landmarks(path)) as marks:
        return index_landmarks(db, label, marks)
