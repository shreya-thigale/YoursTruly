(() => {
  const formatTime = total => {
    const n = Math.max(0, Math.floor(total));
    const h = Math.floor(n / 3600);
    const m = Math.floor((n % 3600) / 60);
    const s = n % 60;
    return [h, m, s].map(value => String(value).padStart(2, "0")).join(":");
  };

  const timer = document.querySelector("[data-focus-timer]");
  if (timer) {
    const mode = timer.dataset.mode;
    const state = timer.dataset.state;
    const base = Number(timer.dataset.seconds || 0);
    const duration = Number(timer.dataset.duration || 0);
    const started = Number(timer.dataset.started || 0) * 1000;

    const render = () => {
      const elapsed = base + (state === "running" ? Math.max(0, Math.floor((Date.now() - started) / 1000)) : 0);
      const shown = mode === "countdown" ? Math.max(0, duration - elapsed) : elapsed;
      timer.textContent = formatTime(shown);
      if (mode === "countdown" && shown === 0 && state === "running") {
        const finishForm = document.querySelector("[data-finish-form]");
        if (finishForm && !finishForm.dataset.submitted) {
          finishForm.dataset.submitted = "true";
          finishForm.requestSubmit();
        }
      }
    };

    render();
    if (state === "running") window.setInterval(render, 250);
  }

  const radios = document.querySelectorAll('input[name="mode"]');
  const fields = document.querySelector("[data-countdown-fields]");
  const idle = document.querySelector("[data-idle-clock]");
  const updateMode = () => {
    const mode = document.querySelector('input[name="mode"]:checked')?.value || "stopwatch";
    if (fields) fields.hidden = mode !== "countdown";
    if (idle) idle.textContent = mode === "countdown" ? "00:25:00" : "00:00:00";
  };
  radios.forEach(radio => radio.addEventListener("change", updateMode));
  updateMode();

  document.querySelectorAll("[data-history-seconds]").forEach(node => {
    const seconds = Math.max(0, Number(node.dataset.historySeconds || 0));
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    node.textContent = hours ? `${hours}h ${minutes}m` : `${minutes}m ${seconds % 60}s`;
  });

  const form = document.querySelector("#focus-start-form");
  form?.addEventListener("submit", event => {
    const mode = document.querySelector('input[name="mode"]:checked')?.value;
    if (mode === "countdown") {
      const hours = Number(form.elements.duration_hours.value || 0);
      const minutes = Number(form.elements.duration_minutes.value || 0);
      const total = hours * 60 + minutes;
      if (!Number.isInteger(hours) || !Number.isInteger(minutes) || hours < 0 || hours > 23 || minutes < 0 || minutes > 59 || total < 1 || total > 1440) {
        event.preventDefault();
        window.alert("Choose a countdown between 1 minute and 24 hours.");
      }
    }
  });
})();


document.querySelectorAll("[data-delete-session]").forEach(form => {
  form.addEventListener("submit", event => {
    if (!window.confirm("Delete this focus session from your history?")) event.preventDefault();
  });
});
