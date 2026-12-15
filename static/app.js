document.querySelectorAll("[data-timer]").forEach(el => {
  const base = Number(el.dataset.seconds || 0);
  const started = el.dataset.started ? Number(el.dataset.started) : null;
  const render = () => {
    const elapsed = base + (started ? Math.max(0, Math.floor(Date.now()/1000 - started)) : 0);
    const h = String(Math.floor(elapsed/3600)).padStart(2,"0");
    const m = String(Math.floor((elapsed%3600)/60)).padStart(2,"0");
    const s = String(elapsed%60).padStart(2,"0");
    el.textContent = `${h}:${m}:${s}`;
  };
  render(); setInterval(render, 1000);
});
