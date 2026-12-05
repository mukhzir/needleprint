# Needleprint

Give Needleprint two seconds of audio. It searches your local WAV collection and reports which recording the clip came from and where it starts. The fingerprint extractor, SQLite index, and matcher run in Python with no third-party packages.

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

The benchmark covers three recordings, three start times per recording, and two noise levels. The 27 unfamiliar tunes use the same instrument and note palette. These results measure a small synthetic collection. Recognition of room recordings, pitch changes, and large catalogs is unmeasured.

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

## Inspect and test

| File | What to look for |
| --- | --- |
| [fingerprint.py](fingerprint.py) | FFT, landmark hashes, SQLite indexing, offset voting |
| [examples.py](examples.py) | Original audio generator, noise levels, benchmark cases |
| [test_needleprint.py](test_needleprint.py) | Duplicate recordings, index replacement, timing, stereo and rate conversion |

Run `python -m unittest -v` for regression tests. The same tests and benchmark run in GitHub Actions. The current matcher keeps candidate offsets in memory. Catalog-size and memory benchmarks are the next engineering milestone.
