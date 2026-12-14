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

### Find a clip that plays too fast or too slow

Try the [2% faster clip](https://mukhzir.github.io/needleprint/drift.html#speed-1.02x) from the playback experiment. The default search returns `No confident match`. With `--search-speed`, it finds **tune-4100 at 0.384 s**, about 6 ms from the original start.

```sh
python needleprint.py add drift.db tune-4100 docs/audio/tune-4100.wav
python needleprint.py find drift.db docs/audio/drift-speed-1.02x.wav
python needleprint.py find drift.db docs/audio/drift-speed-1.02x.wav --search-speed
```

The option tries 98%, 99%, 100%, 101% and 102% playback against the same index. It takes five matching passes, so ordinary searches still use one. Use it for a constant speed change that affects pitch and tempo together. The timestamp refers to the original recording.

## Scan a mix into a cue sheet

Which recordings appear in a longer WAV? The demo also writes `mix.wav`, a 12-second sequence of Copper Wire, four seconds of silence, and Paper Moon. After indexing the recordings above, run either command. [Play the mix and inspect its cue sheet](https://mukhzir.github.io/needleprint/cue-sheet.html)

```sh
python needleprint.py scan library.db demo/mix.wav
python needleprint.py scan library.db demo/mix.wav --json
```

| Starts of matching probes | Result | Windows | First estimated position in the source |
| --- | --- | ---: | ---: |
| 0–3 s | Copper Wire | 4 | 1.008 s |
| 4–6 s | Unmatched | 3 | — |
| 7–10 s | Paper Moon | 4 | 1.024 s |

A probe is a two-second window. The scanner starts one every second while a full window fits, and combines consecutive matches when their source timestamps advance together. The first and last probe times tell you where those windows **start**. For example, Paper Moon enters the mix at 8 s. The window starting at 7 s already contains one second of it and earns a match. Use the timestamps to navigate a recording; exact edit boundaries need a finer measurement.

The scan reads the WAV in blocks. An unmatched run appears in JSON with a null label and reference offset. A jump to another position in the same recording begins a new run.

## How a match earns its score

1. **Measure the spectrum.** Convert the input to mono at 8 kHz. Slide a 256-sample Hann window in 16 ms steps and find up to two prominent frequency peaks per frame.
2. **Index local patterns.** Pair each peak with peaks three, seven, and thirteen frames ahead. Store the frequency pair, time gap, track ID, and anchor frame in SQLite.
3. **Recover the offset.** Matching landmarks vote for a recording and a time shift. A decision requires agreement across query frames, at least half of all query landmarks, and a lead over the next recording. A shared note alone is weak evidence.

The first scoring rule counted aligned frames alone. It gave false matches on two of three unfamiliar melodies. Checking how many landmark pairs agree at the same offset corrected those cases and rejected 24 additional, previously unused tunes.

## How much memory does indexing need?

The `add` command reads one second of audio at a time. A 16 ms step doesn't divide evenly into a second, so the decoder keeps the samples needed to finish the next window. The matcher holds up to 14 frames of peaks to pair each anchor with frames 3, 7, and 13 steps ahead. SQLite receives the resulting landmarks as they're produced.

Replacing a label takes one transaction. If the WAV ends earlier than its header promises or contains no usable landmarks, the previous recording stays searchable. Existing indexes work without rebuilding.

| Mono WAV at 8 kHz | Landmarks | Whole file | One-second blocks |
| ---: | ---: | ---: | ---: |
| 4 seconds | 2,896 | 1.134 MiB | 0.329 MiB |
| 16 seconds | 11,896 | 4.531 MiB | 0.329 MiB |

Run `python index_benchmark.py --seconds 4 16` to repeat the comparison, or omit the arguments to include a 64-second recording. Each run indexes the same seeded WAV twice and checks every landmark in order. The whole-file column uses `add` with `load_wav`. The block column uses `add_wav`, the same path as the CLI.

These are peak Python allocations during decoding and indexing on Windows x64 with Python 3.12.14 and SQLite 3.53.1. They exclude WAV generation, native SQLite allocations, and OS caches. Higher sample rates and stereo input can require more memory per block.

## What changes as the catalog grows?

The original matcher kept sets of matching frames for every candidate offset across all tracks. The current matcher reads SQLite results in track and frame order, counts each matching frame once per offset, and discards a track’s counters when it has its best score.

| Four-second tracks | SQLite index | Peak Python allocations before | Peak Python allocations after |
| ---: | ---: | ---: | ---: |
| 3 | 0.328 MiB | 1.545 MiB | 0.100 MiB |
| 8 | 0.832 MiB | 3.218 MiB | 0.101 MiB |
| 16 | 1.691 MiB | 6.202 MiB | 0.102 MiB |

Both versions found all three known clips within 16 ms of the correct offset and rejected both unfamiliar clips at every size. Each cell reports the largest peak across the same five queries. SQLite sorting, OS caches, and the prebuilt input clips are outside the Python allocation measurement.

Run `python scale_benchmark.py` to repeat the experiment. The script also reports median query latency in a separate untraced pass. These measurements used Python 3.12.14 and SQLite 3.53.1 on Windows x64. To reproduce the “before” column, run the same script with `examples.py` and `fingerprint.py` from the [first release commit](https://github.com/mukhzir/needleprint/tree/c351ff3486548701342d8c9bc5932449ff88daac).

## How far can playback speed drift?

[Listen at 2% faster playback](https://mukhzir.github.io/needleprint/drift.html#speed-1.02x). For this excerpt, the default search misses the tune and the five-speed search locates it 5.6 ms late. Now try the [80 ms echo](https://mukhzir.github.io/needleprint/drift.html#echo-80ms). Both modes find the tune but place it 26.4 ms early.

The two players use 16-bit WAV files. **This excerpt** shows the result for the WAV you hear. **Benchmark** counts how often each mode finds the correct recording within 16 ms across all indexed clips in the selected condition. It also reports how many unfamiliar clips each mode rejects. Change the condition and copy the page URL to share that example.

Run `python stress_benchmark.py` to replay 12 indexed excerpts and 12 unfamiliar excerpts under each condition. Four new seeded tunes form the index. Four more supply the unfamiliar clips. All eight use the same synthesizer. Each two-second query starts at one of three fixed positions between analysis frames.

| Query condition | Correct track within 16 ms | Correct track, timestamp off by over 16 ms | No match on known clip | Unfamiliar clips rejected |
| --- | ---: | ---: | ---: | ---: |
| Clean | 12/12 | 0 | 0 | 12/12 |
| Echo, 80 ms at half amplitude | 8/12 | 4 | 0 | 12/12 |
| Hard clipping at ±0.15 | 12/12 | 0 | 0 | 12/12 |
| 2% slower | 3/12 | 3 | 6 | 12/12 |
| 1% slower | 8/12 | 3 | 1 | 12/12 |
| 1% faster | 10/12 | 2 | 0 | 12/12 |
| 2% faster | 1/12 | 4 | 7 | 12/12 |

The echo preserved every track ID, yet moved four reported starts outside the tolerance. Playing clips 2% faster produced seven misses and only one timestamp within tolerance. The speed test uses linear interpolation, so pitch and tempo change together. These measurements cover synthetic mono signals. An actual microphone or room adds effects outside this experiment.

Run `python stress_benchmark.py --json` for all 168 decisions, including the seed, original sample position, returned label, and returned timestamp. Each condition uses the same clips so you can compare a single excerpt across rows.

### Does searching nearby speeds help?

Run `python stress_benchmark.py --search-speed` to repeat all 168 queries. Across the four speed changes, the number of correct tracks located within 16 ms rose from **22/48 to 47/48**. The remaining clip matched the right track outside the timing tolerance. Both modes rejected all 48 unfamiliar clips at those speeds. Results for clean, clipped and echoing audio stayed the same by count.

| Playback speed | Default within 16 ms | Speed search within 16 ms |
| --- | ---: | ---: |
| 0.98× | 3/12 | 12/12 |
| 0.99× | 8/12 | 12/12 |
| 1.01× | 10/12 | 12/12 |
| 1.02× | 1/12 | 11/12 |

Each pass uses linear interpolation to undo one possible speed change. The resulting clips have different lengths, so the matcher compares the fraction of landmarks that agree at one offset. Each recording keeps its strongest result across speeds. Two recordings that match closely at different speeds can still trigger `No confident match`.

## Inspect and test

| File | What to look for |
| --- | --- |
| [fingerprint.py](fingerprint.py) | FFT, landmark hashes, SQLite indexing, offset voting |
| [streaming.py](streaming.py) | One-second WAV reads and analysis windows across block boundaries |
| [test_streaming.py](test_streaming.py) | Landmark equality, incremental writes, and rollback on damaged audio |
| [index_benchmark.py](index_benchmark.py) | Compare peak allocations and verify the stored rows |
| [cues.py](cues.py) | Streaming probes, unmatched gaps, and grouping by source timing |
| [examples.py](examples.py) | Original audio generator, noise levels, benchmark cases |
| [test_needleprint.py](test_needleprint.py) | Duplicate recordings, index replacement, timing, stereo and rate conversion |
| [test_voting.py](test_voting.py) | Exact offset ties, overlapping votes, and frame-count boundaries |
| [scale_benchmark.py](scale_benchmark.py) | Fixed queries, catalog sizes, memory and latency measurements |
| [build_listening_room.py](build_listening_room.py) | Regenerate the listening challenge, cue sheet and two-mode playback comparison |

Run `python -m unittest -v` for regression tests. To rebuild the demo, run `python build_listening_room.py` and open `docs/drift.html`. The generator runs all 168 synthetic queries in each mode, then computes both sets of answers for the seven encoded excerpts. GitHub Actions checks the rebuilt data and audio against the committed files.
