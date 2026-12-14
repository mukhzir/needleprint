const LISTENING_ROOM = {
  "tracks": [
    {
      "id": "copper-wire",
      "title": "Copper Wire",
      "file": "audio/copper-wire.wav"
    },
    {
      "id": "paper-moon",
      "title": "Paper Moon",
      "file": "audio/paper-moon.wav"
    },
    {
      "id": "night-ferry",
      "title": "Night Ferry",
      "file": "audio/night-ferry.wav"
    }
  ],
  "cases": [
    {
      "id": "A",
      "file": "audio/clue-a.wav",
      "track": "night-ferry",
      "seconds": 2.4,
      "votes": 115,
      "frames": 121
    },
    {
      "id": "B",
      "file": "audio/clue-b.wav",
      "track": "copper-wire",
      "seconds": 4.928,
      "votes": 119,
      "frames": 121
    },
    {
      "id": "C",
      "file": "audio/clue-c.wav",
      "track": "paper-moon",
      "seconds": 1.6,
      "votes": 119,
      "frames": 121
    }
  ],
  "mix": {
    "file": "audio/mix.wav",
    "probes": [
      {
        "label": "copper-wire",
        "first_probe_s": 0,
        "last_probe_s": 3,
        "first_reference_s": 1.008,
        "windows": 4
      },
      {
        "label": null,
        "first_probe_s": 4,
        "last_probe_s": 6,
        "first_reference_s": null,
        "windows": 3
      },
      {
        "label": "paper-moon",
        "first_probe_s": 7,
        "last_probe_s": 10,
        "first_reference_s": 1.024,
        "windows": 4
      }
    ]
  },
  "drift": {
    "source": "audio/tune-4100.wav",
    "label": "tune-4100",
    "start": 0.378375,
    "tolerance": 0.016,
    "trials": [
      {
        "condition": "clean",
        "file": "audio/drift-clean.wav",
        "default": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      },
      {
        "condition": "echo-80ms",
        "file": "audio/drift-echo-80ms.wav",
        "default": {
          "label": "tune-4100",
          "seconds": 0.352,
          "benchmark": {
            "located": 8,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.352,
          "benchmark": {
            "located": 8,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      },
      {
        "condition": "clip-at-0.15",
        "file": "audio/drift-clip-at-0.15.wav",
        "default": {
          "label": "tune-4100",
          "seconds": 0.368,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.368,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      },
      {
        "condition": "speed-0.98x",
        "file": "audio/drift-speed-0.98x.wav",
        "default": {
          "label": null,
          "seconds": null,
          "benchmark": {
            "located": 3,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      },
      {
        "condition": "speed-0.99x",
        "file": "audio/drift-speed-0.99x.wav",
        "default": {
          "label": "tune-4100",
          "seconds": 0.368,
          "benchmark": {
            "located": 8,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      },
      {
        "condition": "speed-1.01x",
        "file": "audio/drift-speed-1.01x.wav",
        "default": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 10,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 12,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      },
      {
        "condition": "speed-1.02x",
        "file": "audio/drift-speed-1.02x.wav",
        "default": {
          "label": null,
          "seconds": null,
          "benchmark": {
            "located": 1,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        },
        "speed": {
          "label": "tune-4100",
          "seconds": 0.384,
          "benchmark": {
            "located": 11,
            "known": 12,
            "rejected": 12,
            "unfamiliar": 12
          }
        }
      }
    ]
  }
};
