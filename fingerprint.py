"""Landmark extraction and time-offset voting for short audio recordings."""

import math
import sqlite3
import sys
import wave
from array import array
from collections import Counter, defaultdict, deque
from heapq import merge
from itertools import groupby, islice
from operator import itemgetter
from pathlib import Path

RATE, WINDOW, HOP = 8000, 256, 128
WINDOW_WEIGHTS = [0.5 - 0.5 * math.cos(2 * math.pi * i / (WINDOW - 1)) for i in range(WINDOW)]
BIT_REVERSE = [int(f"{i:08b}"[::-1], 2) for i in range(WINDOW)]
ROOTS = [complex(math.cos(-2 * math.pi * i / WINDOW), math.sin(-2 * math.pi * i / WINDOW))
         for i in range(WINDOW // 2)]


def load_wav(path):
    with wave.open(str(path), "rb") as wav:
        return read_wav_frames(wav, wav.getnframes())


def read_wav_frames(wav, count):
    """Decode exactly count source frames at Needleprint's analysis rate."""
    channels, rate = wav.getnchannels(), wav.getframerate()
    if wav.getsampwidth() != 2 or channels not in (1, 2) or rate < RATE:
        raise ValueError("Use a 16-bit PCM WAV, mono or stereo, sampled at 8 kHz or higher")
    raw = wav.readframes(count)
    if len(raw) != count * channels * 2:
        raise ValueError("WAV audio is truncated")
    samples = array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    if channels == 2:
        samples = [(l + r) / 2 for l, r in zip(samples[::2], samples[1::2])]
    if rate == RATE:
        return [v / 32768 for v in samples]
    # Average each source interval while reducing to the analysis rate.
    output = []
    for i in range(len(samples) * RATE // rate):
        left, right = i * rate // RATE, (i + 1) * rate // RATE
        output.append(sum(samples[left:right]) / ((right - left) * 32768))
    return output


def spectral_peaks(signal, start):
    x = [signal[start + i] * WINDOW_WEIGHTS[i] for i in BIT_REVERSE]
    width = 2
    while width <= WINDOW:
        half = width // 2
        for block in range(0, WINDOW, width):
            for j in range(half):
                a = block + j
                even, odd = x[a], x[a + half] * ROOTS[j * WINDOW // width]
                x[a], x[a + half] = even + odd, even - odd
        width *= 2
    magnitudes = [abs(v) for v in x[:WINDOW // 2]]
    floor = max(0.035, max(magnitudes) * 0.12)
    peaks = [i for i in range(3, len(magnitudes) - 1)
             if magnitudes[i] > floor and magnitudes[i - 1] < magnitudes[i] >= magnitudes[i + 1]]
    return sorted(peaks, key=magnitudes.__getitem__, reverse=True)[:2]


def landmarks(signal):
    starts = range(0, len(signal) - WINDOW + 1, HOP)
    yield from landmarks_from_peaks(spectral_peaks(signal, i) for i in starts)


def landmarks_from_peaks(peaks):
    """Pair each anchor with up to three later frames, in original frame order."""
    gaps = (3, 7, 13)
    peaks = iter(peaks)
    upcoming = deque(islice(peaks, gaps[-1] + 1))
    frame = 0
    while upcoming:
        for gap in gaps:
            if gap >= len(upcoming):
                break
            for first in upcoming[0]:
                for second in upcoming[gap]:
                    yield (first << 12) | (second << 4) | gap, frame
        upcoming.popleft()
        following = next(peaks, None)
        if following is not None:
            upcoming.append(following)
        frame += 1


def connect(path, *, create):
    if not create and not Path(path).is_file():
        raise ValueError(f"Index does not exist: {path}")
    db = sqlite3.connect(path)
    if create:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS tracks (id INTEGER PRIMARY KEY, label TEXT UNIQUE NOT NULL);
            CREATE TABLE IF NOT EXISTS marks (key INTEGER, track INTEGER, frame INTEGER);
            CREATE INDEX IF NOT EXISTS by_hash ON marks(key);
            CREATE INDEX IF NOT EXISTS by_track ON marks(track);
        """)
    return db


def add(db, label, signal):
    return index_landmarks(db, label, landmarks(signal))


def index_landmarks(db, label, marks):
    """Replace a recording atomically, consuming its landmarks only once."""
    with db:
        db.execute("INSERT OR IGNORE INTO tracks(label) VALUES (?)", (label,))
        track, = db.execute("SELECT id FROM tracks WHERE label=?", (label,)).fetchone()
        db.execute("DELETE FROM marks WHERE track=?", (track,))
        rows = ((key, track, frame) for key, frame in marks)
        count = db.executemany("INSERT INTO marks VALUES (?,?,?)", rows).rowcount
        # An empty stream must roll back the deletion just like a late read error.
        if not count:
            raise ValueError("Too little audible material to index")
    return count


def _matching_rows(db, query):
    """Stream indexed landmarks in track and frame order across parameter batches."""
    keys = list(query)
    streams = []
    for start in range(0, len(keys), 400):
        group = keys[start:start + 400]
        params = ",".join("?" for _ in group)
        streams.append(db.execute(
            f"SELECT track, frame, key FROM marks WHERE key IN ({params}) ORDER BY track, frame, key",
            group,
        ))
    return merge(*streams)


def identify(db, signal):
    query = defaultdict(list)
    for key, frame in landmarks(signal):
        query[key].append(frame)
    if len(query) < 8:
        return None
    total = len({t for times in query.values() for t in times})
    query_marks = sum(map(len, query.values()))
    best = {}
    for track, rows in groupby(_matching_rows(db, query), key=itemgetter(0)):
        hits, votes = Counter(), Counter()
        for frame, batch in groupby(rows, key=itemgetter(1)):
            # At a fixed offset, one reference frame maps to one query frame.
            # Credit coverage once even when several landmark pairs agree.
            frame_offsets = set()
            for _, _, key in batch:
                for query_frame in query[key]:
                    if frame >= query_frame:
                        offset = frame - query_frame
                        hits[offset] += 1
                        frame_offsets.add(offset)
            votes.update(frame_offsets)
        if hits:
            best[track] = max((count, votes[offset], -offset) for offset, count in hits.items())
    ranked = sorted(best, key=best.get, reverse=True)
    if not ranked:
        return None
    winner = ranked[0]
    matching_marks, votes, neg_offset = best[winner]
    runner = best[ranked[1]][0] if len(ranked) > 1 else 0
    # A shared pitch can support many frames. Also require the surrounding
    # pairs to agree at that offset, and a clear lead over another recording.
    if (votes < max(12, total * 0.50) or matching_marks < query_marks * 0.50
            or matching_marks - runner < max(8, query_marks * 0.08)):
        return None
    label, = db.execute("SELECT label FROM tracks WHERE id=?", (winner,)).fetchone()
    return label, -neg_offset * HOP / RATE, votes, total
