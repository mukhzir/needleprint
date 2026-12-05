(() => {
  "use strict";

  const byId = id => document.getElementById(id);
  const errorBox = byId("load-error");
  function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
  }
  if (typeof LISTENING_ROOM === "undefined" || !LISTENING_ROOM.cases.length) {
    showError("The listening examples could not load. Refresh the page to try again.");
    return;
  }

  const { tracks, cases } = LISTENING_ROOM;
  const caseButtons = [];
  const trackControls = new Map();
  const clueButton = byId("play-clue");
  const matchButton = byId("play-match");
  let round = 0;
  let active = null;

  function playButton(button, label, playing) {
    button.textContent = playing ? "Stop" : label;
    button.setAttribute("aria-pressed", String(playing));
  }

  function updateControls() {
    const key = active?.key;
    document.body.classList.toggle("playing", Boolean(active));
    playButton(clueButton, "Play clue", key === "clue");
    playButton(matchButton, "Play from match", key === "match");
    for (const [id, { title, audition }] of trackControls) {
      const playing = key === "track-" + id;
      const action = (playing ? "Stop " : "Audition ") + title;
      audition.textContent = playing ? "■" : "▶";
      audition.title = action;
      audition.setAttribute("aria-label", action);
      audition.setAttribute("aria-pressed", String(playing));
    }
  }

  function stopAudio(status = "Ready to listen") {
    if (active) active.audio.pause();
    active = null;
    byId("player-status").textContent = status;
    byId("progress").value = 0;
    byId("elapsed").textContent = "0:00";
    updateControls();
  }

  function toggleAudio(key, file, name, offset = 0) {
    const wasPlaying = active?.key === key;
    stopAudio();
    if (wasPlaying) return;
    errorBox.hidden = true;
    const audio = new Audio(file);
    active = { key, audio };
    byId("player-status").textContent = "Loading " + name + "…";
    updateControls();
    const current = () => active?.audio === audio;
    function failed() {
      if (!current()) return;
      stopAudio();
      showError("Audio could not play. Check your sound and connection, then try again.");
    }
    audio.addEventListener("loadedmetadata", () => {
      if (current() && offset > 0) audio.currentTime = offset;
    });
    audio.addEventListener("playing", () => {
      if (current()) byId("player-status").textContent = "Playing " + name;
    });
    audio.addEventListener("timeupdate", () => {
      if (!current() || !Number.isFinite(audio.duration)) return;
      const time = Math.floor(audio.currentTime);
      byId("elapsed").textContent = Math.floor(time / 60) + ":" + String(time % 60).padStart(2, "0");
      byId("progress").value = audio.duration > 0 ? audio.currentTime / audio.duration : 0;
    });
    audio.addEventListener("ended", () => {
      if (current()) stopAudio("Finished " + name);
    });
    audio.addEventListener("error", failed);
    audio.play().catch(failed);
  }

  function resetRound(index) {
    round = index;
    stopAudio();
    errorBox.hidden = true;
    byId("result").hidden = true;
    byId("clue-title").textContent = "Noisy excerpt " + String(index + 1).padStart(2, "0");
    caseButtons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
    for (const { row, guess } of trackControls.values()) {
      row.classList.remove("matched");
      guess.disabled = false;
    }
  }

  function reveal(id) {
    const clue = cases[round];
    const match = trackControls.get(clue.track);
    stopAudio();
    for (const [trackId, { row, guess }] of trackControls) {
      row.classList.toggle("matched", trackId === clue.track);
      guess.disabled = true;
    }
    const heading = byId("result-title");
    heading.textContent = (id === clue.track ? "You got it" : "The match was") + " · " + match.title;
    byId("result-detail").textContent = "Needleprint located this clip at " + clue.seconds.toFixed(3)
      + " s. " + clue.votes + " of " + clue.frames + " query frames aligned.";
    byId("result").hidden = false;
    heading.focus();
  }

  cases.forEach((_, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "round";
    button.textContent = "Clip " + String(index + 1).padStart(2, "0");
    button.addEventListener("click", () => resetRound(index));
    byId("round-buttons").append(button);
    caseButtons.push(button);
  });

  for (const { id, title, file } of tracks) {
    const row = document.createElement("li");
    row.className = "track";
    const audition = document.createElement("button");
    audition.type = "button";
    audition.className = "audition";
    audition.addEventListener("click", () => toggleAudio("track-" + id, file, title));
    const name = document.createElement("span");
    name.className = "track-name";
    name.textContent = title;
    const guess = document.createElement("button");
    guess.type = "button";
    guess.className = "guess";
    guess.textContent = "Pick";
    guess.setAttribute("aria-label", "Pick " + title);
    guess.addEventListener("click", () => reveal(id));
    row.append(audition, name, guess);
    byId("tracks").append(row);
    trackControls.set(id, { title, file, row, guess, audition });
  }

  clueButton.disabled = false;
  clueButton.addEventListener("click", () => toggleAudio("clue", cases[round].file, "clue " + (round + 1)));
  matchButton.addEventListener("click", () => {
    const clue = cases[round];
    const match = trackControls.get(clue.track);
    toggleAudio("match", match.file, match.title, clue.seconds);
  });
  byId("retry").addEventListener("click", () => {
    resetRound(round);
    clueButton.focus();
  });
  resetRound(0);
})();
