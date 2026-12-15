(() => {
  const formatTime = total => {
    const n = Math.max(0, Math.floor(total));
    const h = Math.floor(n / 3600), m = Math.floor((n % 3600) / 60), s = n % 60;
    return h ? `${String(h).padStart(2,"0")}:${String(m).padStart(2,"0")}:${String(s).padStart(2,"0")}` : `${String(m).padStart(2,"0")}:${String(s).padStart(2,"0")}`;
  };
  const timer = document.querySelector("[data-focus-timer]");
  if (timer) {
    const mode = timer.dataset.mode, base = Number(timer.dataset.seconds || 0);
    const duration = Number(timer.dataset.duration || 0), started = Number(timer.dataset.started || 0) * 1000;
    let finished = false;
    const render = () => {
      const elapsed = base + Math.max(0, Math.floor((Date.now() - started) / 1000));
      const remaining = mode === "countdown" ? Math.max(0, duration - elapsed) : elapsed;
      timer.textContent = formatTime(remaining);
      if (mode === "countdown" && remaining === 0 && !finished) {
        finished = true;
        document.querySelector("[data-finish-form]")?.requestSubmit();
      }
    };
    render();
    window.setInterval(render, 250);
  }
  const radios = document.querySelectorAll('input[name="mode"]');
  const fields = document.querySelector("[data-countdown-fields]");
  const idle = document.querySelector("[data-idle-clock]");
  const updateMode = () => {
    const mode = document.querySelector('input[name="mode"]:checked')?.value || "stopwatch";
    if (fields) fields.hidden = mode !== "countdown";
    if (idle) idle.textContent = mode === "countdown" ? "25:00" : "00:00";
  };
  radios.forEach(r => r.addEventListener("change", updateMode));
  updateMode();

  const preview = document.querySelector("[data-companion-preview]");
  const choices = document.querySelectorAll("[data-avatar]");
  const upload = document.querySelector("[data-avatar-upload]");
  const note = document.querySelector("[data-upload-note]");
  const key = "yourstruly-focus-avatar-v2";
  const setAvatar = (src, selected = null) => {
    if (!preview || !src) return;
    preview.replaceChildren();
    const img = document.createElement("img");
    img.src = src; img.alt = "Your selected study companion";
    preview.appendChild(img);
    choices.forEach(b => b.classList.toggle("is-selected", b.dataset.avatar === selected));
  };
  choices.forEach(button => button.addEventListener("click", () => {
    setAvatar(button.dataset.avatarSrc, button.dataset.avatar);
    try { localStorage.setItem(key, JSON.stringify({type:"preset", id:button.dataset.avatar})); } catch (_) {}
    if (note) note.textContent = "Companion selected.";
  }));
  upload?.addEventListener("change", () => {
    const file = upload.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) { if (note) note.textContent = "Please choose an image file."; return; }
    if (file.size > 2 * 1024 * 1024) { if (note) note.textContent = "Choose an image smaller than 2 MB."; upload.value = ""; return; }
    const reader = new FileReader();
    reader.onload = () => {
      const value = String(reader.result || "");
      setAvatar(value);
      try { localStorage.setItem(key, JSON.stringify({type:"custom", value})); }
      catch (_) { if (note) note.textContent = "This image is too large to save on this device."; return; }
      if (note) note.textContent = "Your companion is saved on this device.";
    };
    reader.readAsDataURL(file);
  });
  try {
    const saved = JSON.parse(localStorage.getItem(key) || "null");
    if (saved?.type === "custom" && typeof saved.value === "string") setAvatar(saved.value);
    else if (saved?.type === "preset") {
      const button = Array.from(choices).find(b => b.dataset.avatar === saved.id);
      if (button) setAvatar(button.dataset.avatarSrc, saved.id);
    }
  } catch (_) {}
})();
