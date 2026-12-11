"use strict";
const experiment = LISTENING_ROOM.drift;
const source = document.querySelector("#source");
const query = document.querySelector("#query");
const condition = document.querySelector("#condition");
const error = document.querySelector("#audio-error");
const names = {
  "clean": "Unchanged",
  "echo-80ms": "80 ms echo",
  "clip-at-0.15": "Hard clipping",
  "speed-0.98x": "2% slower",
  "speed-0.99x": "1% slower",
  "speed-1.01x": "1% faster",
  "speed-1.02x": "2% faster",
};
source.src = experiment.source;
document.querySelector("#origin").textContent =
  "The excerpt begins " + experiment.start.toFixed(3) + " s into " + experiment.label + ".";
for (const trial of experiment.trials) {
  condition.add(new Option(names[trial.condition], trial.condition));
}

function selectTrial() {
  const trial = experiment.trials[condition.selectedIndex];
  source.pause();
  query.pause();
  error.textContent = "";
  query.src = trial.file;
  let title = "No confident match";
  let timing = "Needleprint returned no recording or timestamp for this excerpt.";
  if (trial.label === experiment.label) {
    const delta = trial.seconds - experiment.start;
    title = Math.abs(delta) <= experiment.tolerance ? "Located within 16 ms" : "Right tune, timestamp outside 16 ms";
    const difference = (Math.abs(delta) * 1000).toFixed(1) + " ms " + (delta < 0 ? "early" : "late");
    timing = "Needleprint placed the start at " + trial.seconds.toFixed(3) + " s, " + difference + ".";
  } else if (trial.label !== null) {
    title = "Different recording identified";
    timing = "Needleprint returned " + trial.label + " at " + trial.seconds.toFixed(3) + " s.";
  }
  document.querySelector("#verdict").textContent = title;
  document.querySelector("#timing").textContent = timing;
}
source.addEventListener("play", () => query.pause());
query.addEventListener("play", () => source.pause());
for (const player of [source, query]) {
  player.addEventListener("error", () => { error.textContent = "This audio file could not be loaded. Reload to try again."; });
}
document.querySelector("#replay").addEventListener("click", async () => {
  try {
    source.currentTime = experiment.start;
    await source.play();
  } catch (reason) {
    if (reason.name !== "AbortError") error.textContent = "Use the original recording’s play button to try again.";
  }
});
condition.addEventListener("change", selectTrial);
selectTrial();
