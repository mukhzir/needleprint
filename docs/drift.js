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
  "The excerpt starts " + experiment.start.toFixed(6) + " s into " + experiment.label + ".";
for (const trial of experiment.trials) {
  condition.add(new Option(names[trial.condition], trial.condition));
}

function showMatch(mode, result) {
  const panel = document.querySelector("#" + mode);
  const batch = document.querySelector("#" + mode + "-batch");
  const { label, seconds, benchmark } = result;
  let title = "No confident match";
  let timing = "No recording or timestamp returned.";
  if (label === experiment.label) {
    const delta = seconds - experiment.start;
    const tolerance = Math.round(experiment.tolerance * 1000) + " ms";
    title = Math.abs(delta) <= experiment.tolerance
      ? "Located within " + tolerance
      : "Right tune, timestamp outside " + tolerance;
    const errorMs = (Math.abs(delta) * 1000).toFixed(1);
    const difference = delta === 0 ? "exactly on time" : errorMs + " ms " + (delta < 0 ? "early" : "late");
    timing = "Found at " + seconds.toFixed(3) + " s, " + difference + ".";
  } else if (label !== null) {
    title = "Different recording identified";
    timing = "Found " + label + " at " + seconds.toFixed(3) + " s.";
  }
  panel.querySelector(".verdict").textContent = title;
  panel.querySelector(".timing").textContent = timing;

  const { located, known, rejected, unfamiliar } = benchmark;
  batch.querySelector("strong").textContent = located + "/" + known;
  batch.querySelector(".meter").style.setProperty("--clips", known);
  batch.querySelector(".meter div").style.width = (100 * located / known) + "%";
  batch.querySelector("p").textContent = rejected + "/" + unfamiliar + " unfamiliar clips rejected";
}

function selectTrial() {
  const trial = experiment.trials[condition.selectedIndex];
  source.pause();
  query.pause();
  error.textContent = "";
  query.src = trial.file;
  document.querySelector("#batch-title").textContent = "Benchmark · " + names[trial.condition];
  showMatch("default", trial.default);
  showMatch("speed", trial.speed);
}

function loadCondition() {
  const requested = location.hash.slice(1);
  const trial = experiment.trials.find(item => item.condition === requested)
    || experiment.trials.find(item => item.condition === "speed-1.02x")
    || experiment.trials[0];
  condition.value = trial.condition;
  selectTrial();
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
condition.addEventListener("change", () => {
  location.hash = condition.value;
});
window.addEventListener("hashchange", loadCondition);
loadCondition();
