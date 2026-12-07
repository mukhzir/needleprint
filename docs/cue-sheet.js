(() => {
  "use strict";
  const audio = document.getElementById("mix-audio");
  const error = document.getElementById("mix-error");
  function report(text) {
    error.textContent = text;
    error.hidden = false;
  }
  if (typeof LISTENING_ROOM === "undefined" || !LISTENING_ROOM.mix) {
    report("The cue sheet could not load. Refresh this page to try again.");
    return;
  }
  const { mix, tracks } = LISTENING_ROOM;
  const titles = new Map(tracks.map(track => [track.id, track.title]));
  audio.addEventListener("error", () => report("The mix could not be played. Refresh this page to try again."));
  audio.src = mix.file;

  for (const probe of mix.probes) {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.className = "probe-name";
    name.textContent = probe.label === null ? "No confident match" : (titles.get(probe.label) || probe.label);
    const detail = document.createElement("div");
    detail.className = "probe-detail";
    const range = document.createElement("span");
    const first = probe.first_probe_s;
    const last = probe.last_probe_s;
    range.textContent = first === last ? "Window starts at " + first + " s"
      : "Window starts " + first + "–" + last + " s · " + probe.windows + " windows";
    detail.append(range);
    if (probe.first_reference_s !== null) {
      const reference = document.createElement("span");
      reference.textContent = "First match in original · " + probe.first_reference_s.toFixed(3) + " s";
      detail.append(reference);
    }
    const play = document.createElement("button");
    play.className = "secondary seek";
    play.type = "button";
    play.textContent = "Play from " + first + " s";
    play.addEventListener("click", () => {
      audio.currentTime = first;
      audio.play().catch(reason => {
        if (reason.name !== "AbortError") report("Playback could not start. Try the audio player above.");
      });
    });
    item.append(name, detail, play);
    document.getElementById("cues").append(item);
  }
})();
