# Needleprint

Give Needleprint two seconds of audio. It searches your local WAV collection and reports which recording the clip came from and where it starts. The fingerprint extractor, SQLite index, and matcher run in Python with no third-party packages.

**Can you recognize the clip before you reveal the match?** Listen to a noisy clue, audition three original recordings, and jump to the timestamp Needleprint found. The Python matcher generates the answers from the same WAVs you hear. [Play the listening challenge](https://mukhzir.github.io/needleprint/)

## Try it in one command

From this repository, run the benchmark with Python 3.9 or later. It synthesizes three original recordings, cuts clips between analysis frames, adds noise, and searches the index.

```sh
python needleprint.py benchmark
```

```text
Known clips identified: 18/18
Unindexed clips rejected: 27/27
Largest offset error among correct matches: 4.6 ms
```

The benchmark covers three recordings, three start times per recording, and two noise levels. The 27 unfamiliar tunes use the same instrument and note palette. Recognition of microphone recordings and pitch-shifted audio is unmeasured.

## Hear the example and search it

```sh
python needleprint.py demo demo
python needleprint.py add library.db copper-wire demo/copper-wire.wav
python needleprint.py add library.db paper-moon demo/paper-moon.wav
python needleprint.py add library.db night-ferry demo/night-ferry.wav
python needleprint.py find library.db demo/query.wav
```

Play `demo/query.wav` and `demo/paper-moon.wav` in an audio player. The query contains a noisy excerpt starting 2.405 seconds into the original. The expected result is **paper-moon at 2.400 s**. For your own clips, use 16-bit mono or stereo PCM WAV at 8 kHz or higher. Reusing an index label replaces its recording.

## How a match earns its score

1. **Measure the spectrum.** Convert the input to mono at 8 kHz. Slide a 256-sample Hann window in 16 ms steps and find up to two prominent frequency peaks per frame.
2. **Index local patterns.** Pair each peak with peaks three, seven, and thirteen frames ahead. Store the frequency pair, time gap, track ID, and anchor frame in SQLite.
3. **Recover the offset.** Matching landmarks vote for a recording and a time shift. A decision requires agreement across query frames, at least half of all query landmarks, and a lead over the next recording. A shared note alone is weak evidence.

The first scoring rule counted aligned frames alone. It gave false matches on two of three unfamiliar melodies. Checking how many landmark pairs agree at the same offset corrected those cases and rejected 24 additional, previously unused tunes.

## What changes as the catalog grows?

The original matcher kept sets of matching frames for every candidate offset across all tracks. The current matcher reads SQLite results in track and frame order, counts each matching frame once per offset, and discards a track’s counters when it has its best score.

| Four-second tracks | SQLite index | Peak Python allocations before | Peak Python allocations after |
| ---: | ---: | ---: | ---: |
| 3 | 0.328 MiB | 1.545 MiB | 0.100 MiB |
| 8 | 0.832 MiB | 3.218 MiB | 0.101 MiB |
| 16 | 1.691 MiB | 6.202 MiB | 0.102 MiB |

Both versions found all three known clips within 16 ms of the correct offset and rejected both unfamiliar clips at every size. Each cell reports the largest peak across the same five queries. SQLite sorting, OS caches, and the prebuilt input clips are outside the Python allocation measurement.

Run `python scale_benchmark.py` to repeat the experiment. The script also reports median query latency in a separate untraced pass. These measurements used Python 3.12.14 and SQLite 3.53.1 on Windows x64. To reproduce the “before” column, run the same script with `examples.py` and `fingerprint.py` from the [first release commit](https://github.com/mukhzir/needleprint/tree/c351ff3486548701342d8c9bc5932449ff88daac).

## Inspect and test

| File | What to look for |
| --- | --- |
| [fingerprint.py](fingerprint.py) | FFT, landmark hashes, SQLite indexing, offset voting |
| [examples.py](examples.py) | Original audio generator, noise levels, benchmark cases |
| [test_needleprint.py](test_needleprint.py) | Duplicate recordings, index replacement, timing, stereo and rate conversion |
| [test_voting.py](test_voting.py) | Exact offset ties, overlapping votes, and frame-count boundaries |
| [scale_benchmark.py](scale_benchmark.py) | Fixed queries, catalog sizes, memory and latency measurements |
| [build_listening_room.py](build_listening_room.py) | Regenerate the six audio files and verify the listening challenge answers |

Run `python -m unittest -v` for regression tests. GitHub Actions also runs the accuracy benchmark, a catalog-size smoke test, and the listening-room generator.
