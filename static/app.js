(() => {
  const themeButton = document.querySelector("[data-theme-toggle]");
  const applyTheme = theme => {
    const selected = theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = selected;
    try { localStorage.setItem("yourstruly-theme", selected); } catch (error) {}
    if (themeButton) {
      const next = selected === "dark" ? "light" : "dark";
      themeButton.setAttribute("aria-label", `Switch to ${next} mode`);
      themeButton.setAttribute("title", `Switch to ${next} mode`);
      const icon = themeButton.querySelector("[aria-hidden='true']");
      const label = themeButton.querySelector(".theme-toggle-label");
      if (icon) icon.textContent = selected === "dark" ? "☀" : "☾";
      if (label) label.textContent = selected === "dark" ? "Light" : "Dark";
    }
  };
  applyTheme(document.documentElement.dataset.theme);
  themeButton?.addEventListener("click", () => {
    applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  });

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
    const progress = document.querySelector("[data-session-progress]");
    const progressFill = document.querySelector("[data-progress-fill]");

    const render = () => {
      const elapsed = base + (state === "running" ? Math.max(0, Math.floor((Date.now() - started) / 1000)) : 0);
      const shown = mode === "countdown" ? Math.max(0, duration - elapsed) : elapsed;
      timer.textContent = formatTime(shown);
      const orbit = document.querySelector(".focus-orbit");
      if (orbit) {
        const bloomProgress = mode === "countdown" && duration > 0
          ? Math.min(1, elapsed / duration)
          : (elapsed % 1500) / 1500;
        orbit.style.setProperty("--bloom-progress", String(bloomProgress));
        orbit.classList.toggle("is-running", state === "running");
        orbit.classList.toggle("is-paused", state !== "running");
        if (mode === "countdown" && shown === 0) orbit.classList.add("is-complete");
      }
      if (progress && progressFill && mode === "countdown" && duration > 0) {
        const percent = Math.min(100, Math.max(0, (elapsed / duration) * 100));
        progressFill.style.width = `${percent}%`;
        progress.setAttribute("aria-valuenow", String(Math.round(percent)));
      }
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
  const idleProgress = document.querySelector("[data-idle-progress]");
  const idleProgressFill = document.querySelector("[data-idle-progress-fill]");
  const hoursInput = document.querySelector('input[name="duration_hours"]');
  const minutesInput = document.querySelector('input[name="duration_minutes"]');
  const updateMode = () => {
    const mode = document.querySelector('input[name="mode"]:checked')?.value || "stopwatch";
    if (fields) fields.hidden = mode !== "countdown";
    if (idle) {
      const hours = Math.max(0, Number(hoursInput?.value || 0));
      const minutes = Math.max(0, Number(minutesInput?.value || 0));
      idle.textContent = mode === "countdown" ? formatTime(hours * 3600 + minutes * 60) : "00:00:00";
    }
    if (idleProgress) idleProgress.hidden = mode !== "countdown";
    if (idleProgressFill) idleProgressFill.style.width = "0%";
  };
  radios.forEach(radio => radio.addEventListener("change", updateMode));
  [hoursInput, minutesInput].forEach(input => input?.addEventListener("input", updateMode));
  updateMode();


  // Convert stored UTC timestamps into each visitor's browser-local timezone.
  document.querySelectorAll("[data-history-date]").forEach(node => {
    const timestamp = new Date(node.dataset.historyDate);
    if (!Number.isNaN(timestamp.getTime())) {
      node.textContent = new Intl.DateTimeFormat(undefined, {
        day: "2-digit", month: "short", year: "numeric",
        hour: "2-digit", minute: "2-digit", hour12: true
      }).format(timestamp);
    }
  });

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

const svgSafeText = value => String(value).replace(/[&<>"']/g, character => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;"
}[character]));

async function makeHabitShareImage(card) {
  const title = card.querySelector(".habit-grid-card-head h3")?.textContent.trim() || "My habit";
  const period = card.querySelector(".habit-grid-card-head p")?.textContent.trim() || "";
  const monthLabel = document.querySelector(".habit-month-heading h2")?.textContent.trim() || "";
  const days = [...card.querySelectorAll(".habit-mini-calendar [data-date]")];
  const firstDate = days[0]?.dataset.date;
  if (!firstDate) throw new Error("No tracker dates found");
  const [year, month] = firstDate.split("-").map(Number);
  const monthIndex = month - 1;
  const firstOffset = (new Date(year, monthIndex, 1).getDay() + 6) % 7;
  const daysInMonth = new Date(year, month, 0).getDate();
  const rows = Math.ceil((firstOffset + daysInMonth) / 7);
  const tracked = new Map(days.map(node => [node.dataset.date, {
    allowed: node.dataset.trackable === "true",
    done: node.dataset.done === "true"
  }]));
  const doneCount = [...tracked.values()].filter(item => item.allowed && item.done).length;
  const trackedCount = [...tracked.values()].filter(item => item.allowed).length;
  const accent = card.style.getPropertyValue("--habit-color").trim() || "#e69cba";
  const titleWords = title.split(/\s+/);
  const titleLines = [];
  let currentLine = "";
  titleWords.forEach(word => {
    if (currentLine && `${currentLine} ${word}`.length > 26) {
      titleLines.push(currentLine);
      currentLine = word;
    } else currentLine = currentLine ? `${currentLine} ${word}` : word;
  });
  if (currentLine) titleLines.push(currentLine);
  const safeLines = titleLines.slice(0, 3);
  if (titleLines.length > 3) safeLines[2] = `${safeLines[2].slice(0, 22)}…`;
  const top = 245 + (safeLines.length - 1) * 58;
  const cell = 104;
  const gap = 18;
  const gridY = top + 265 + (6 - rows) * (cell + gap) / 2;
  const width = 1080;
  const height = Math.max(1350, gridY + rows * 104 + (rows - 1) * 18 + 165);
  const gridWidth = cell * 7 + gap * 6;
  const gridX = (width - gridWidth) / 2;
  const weekNames = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
  const weekdaySvg = weekNames.map((name, column) =>
    `<text x="${gridX + column * (cell + gap) + cell / 2}" y="${gridY - 30}" text-anchor="middle" class="weekday">${name}</text>`).join("");
  const dateSvg = Array.from({ length: daysInMonth }, (_, index) => {
    const number = index + 1;
    const column = (firstOffset + index) % 7;
    const row = Math.floor((firstOffset + index) / 7);
    const x = gridX + column * (cell + gap);
    const y = gridY + row * (cell + gap);
    const key = `${year}-${String(month).padStart(2, "0")}-${String(number).padStart(2, "0")}`;
    const state = tracked.get(key);
    const fill = state?.done ? accent : state?.allowed ? "#fffdfb" : "#f0e9ed";
    const stroke = state?.done ? accent : "#e8dfe1";
    const textColor = state?.done ? "#302532" : state?.allowed ? "#4d4550" : "#b4aab2";
    return `<rect x="${x}" y="${y}" width="${cell}" height="${cell}" rx="18" fill="${fill}" stroke="${stroke}" stroke-width="2"/><text x="${x + cell / 2}" y="${y + 64}" text-anchor="middle" class="day" fill="${textColor}">${number}</text>`;
  }).join("");
  const titleSvg = safeLines.map((line, index) =>
    `<text x="112" y="${245 + index * 58}" class="habit-title">${svgSafeText(line)}</text>`).join("");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">
    <defs><linearGradient id="paper" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fffaf4"/><stop offset="1" stop-color="#f7edf2"/></linearGradient><filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="20" flood-color="#55435a" flood-opacity=".12"/></filter></defs>
    <style>.brand{font:700 23px Arial,sans-serif;letter-spacing:3px;fill:#756a76}.label{font:700 17px Arial,sans-serif;letter-spacing:4px;fill:#917d92}.habit-title{font:600 53px Georgia,serif;fill:#30283a}.period{font:22px Arial,sans-serif;fill:#817783}.month{font:600 31px Georgia,serif;fill:#30283a}.summary{font:600 19px Arial,sans-serif;fill:#736878}.weekday{font:700 17px Arial,sans-serif;letter-spacing:2px;fill:#958997}.day{font:600 30px Arial,sans-serif}</style>
    <rect width="100%" height="100%" fill="url(#paper)"/><circle cx="970" cy="128" r="74" fill="${accent}" opacity=".18"/><circle cx="1000" cy="164" r="25" fill="${accent}" opacity=".45"/>
    <rect x="46" y="48" width="988" height="${height - 96}" rx="38" fill="#fffefd" filter="url(#shadow)"/>
    <text x="112" y="132" class="brand">YOURSTRULY</text><text x="112" y="178" class="label">MY HABIT TRACKER</text>
    ${titleSvg}<text x="112" y="${top + 45}" class="period">${svgSafeText(period)}</text>
    <rect x="108" y="${top + 88}" width="250" height="58" rx="29" fill="${accent}" opacity=".28"/><text x="233" y="${top + 126}" text-anchor="middle" class="month">${svgSafeText(monthLabel)}</text>
    <text x="965" y="${top + 125}" text-anchor="end" class="summary">${doneCount} / ${trackedCount} days</text>
    ${weekdaySvg}${dateSvg}
    <line x1="108" y1="${height - 113}" x2="972" y2="${height - 113}" stroke="#ece4e8" stroke-width="2"/>
    <text x="112" y="${height - 72}" class="summary">Every little step counts.</text><text x="968" y="${height - 72}" text-anchor="end" class="summary">yourstruly.app</text>
  </svg>`;
  const svgUrl = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const image = new Image();
    image.src = svgUrl;
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = reject;
    });
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d").drawImage(image, 0, 0, width, height);
    const png = await new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error("Image export failed")), "image/png"));
    return { png, title };
  } finally {
    URL.revokeObjectURL(svgUrl);
  }
}

document.querySelectorAll("[data-share-habit]").forEach(button => {
  button.addEventListener("click", async () => {
    const card = button.closest(".habit-grid-card");
    if (!card || button.disabled) return;
    button.disabled = true;
    const originalLabel = button.innerHTML;
    button.innerHTML = "Preparing…";
    try {
      const { png, title } = await makeHabitShareImage(card);
      const fileName = `yourstruly-${title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "habit"}.png`;
      const file = new File([png], fileName, { type: "image/png" });
      if (navigator.share && navigator.canShare?.({ files: [file] })) {
        try {
          await navigator.share({ files: [file], title: `${title} · Habit tracker`, text: "A little progress, beautifully tracked." });
        } catch (error) {
          if (error.name !== "AbortError") throw error;
        }
      } else {
        const imageUrl = URL.createObjectURL(png);
        const download = document.createElement("a");
        download.href = imageUrl;
        download.download = fileName;
        document.body.appendChild(download);
        download.click();
        download.remove();
        window.setTimeout(() => URL.revokeObjectURL(imageUrl), 1000);
      }
    } catch (error) {
      window.alert("The habit image could not be prepared. Please try again.");
    } finally {
      button.disabled = false;
      button.innerHTML = originalLabel;
    }
  });
});

document.querySelectorAll("[data-habit-toggle]").forEach(form => {
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const button = form.querySelector("[data-habit-day]");
    const status = form.elements.status;
    if (!button || !status || button.disabled) return;
    const wasDone = button.dataset.done === "true";
    const setDone = done => {
      const priorState = button.dataset.done === "true";
      if (priorState !== done) {
        const habitCard = form.closest(".habit-grid-card");
        const monthCount = habitCard?.querySelector("[data-habit-count]");
        if (monthCount) monthCount.textContent = String(Math.max(0, Number(monthCount.textContent) + (done ? 1 : -1)));
      }
      button.dataset.done = String(done);
      button.classList.toggle("is-done", done);
      button.setAttribute("aria-pressed", String(done));
      button.setAttribute("aria-label", button.getAttribute("aria-label").replace(/completed, click to clear|not completed, click to mark complete/, done ? "completed, click to clear" : "not completed, click to mark complete"));
      status.value = done ? "done" : "clear";
    };
    setDone(!wasDone);
    button.disabled = true;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
        body: new FormData(form)
      });
      if (!response.ok) throw new Error("Habit could not be updated");
      const result = await response.json();
      setDone(result.done);
    } catch (error) {
      setDone(wasDone);
      window.alert("Your habit check-in could not be saved. Please try again.");
    } finally {
      button.disabled = false;
    }
  });
});

document.querySelectorAll(".calendar-day[data-calendar-day-url]").forEach(day => {
  day.addEventListener("click", event => {
    if (event.target.closest("a, button, form, details, summary, input, select, textarea, label")) return;
    window.location.assign(day.dataset.calendarDayUrl);
  });
});

document.querySelectorAll("[data-task-toggle]").forEach(form => {
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const button = form.querySelector("button");
    const row = form.closest(".expanded-entry, .task-manage");
    if (!button || !row || button.disabled) return;
    const wasDone = button.classList.contains("is-checked");
    const titleNode = row.querySelector(".expanded-entry-copy b, .task-title");
    const title = titleNode?.textContent.trim() || "task";
    const setDone = done => {
      button.classList.toggle("is-checked", done);
      button.setAttribute("aria-pressed", String(done));
      button.setAttribute("aria-label", `${done ? "Reopen" : "Complete"} ${title}`);
      button.textContent = done ? "✓" : "";
      row.classList.toggle("is-done", done);
      titleNode?.classList.toggle("strike", done);
      const status = row.querySelector(".expanded-entry-copy small");
      if (status) status.textContent = done ? "Completed" : "To do";
    };
    setDone(!wasDone);
    button.disabled = true;
    row.classList.add("is-pending");
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
        body: new FormData(form)
      });
      if (!response.ok) throw new Error("Could not update task");
      const result = await response.json();
      setDone(result.done);
    } catch (error) {
      setDone(wasDone);
      window.alert("Your task could not be updated. Please try again.");
    } finally {
      button.disabled = false;
      row.classList.remove("is-pending");
    }
  });
});

document.querySelectorAll("[data-task-edit-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    const item = button.closest("[data-task-id]");
    const editor = item?.querySelector(".task-edit-form");
    if (!editor) return;
    const opening = editor.hidden;
    editor.hidden = !opening;
    button.setAttribute("aria-expanded", String(opening));
    button.textContent = opening ? "Close" : "Edit";
    if (opening) editor.querySelector('input[name="title"]')?.focus();
  });
});

document.querySelectorAll("[data-task-edit-cancel]").forEach(button => {
  button.addEventListener("click", () => {
    const item = button.closest("[data-task-id]");
    const editor = item?.querySelector(".task-edit-form");
    const toggle = item?.querySelector("[data-task-edit-toggle]");
    if (!editor || !toggle) return;
    editor.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
    toggle.textContent = "Edit";
    toggle.focus();
  });
});

document.querySelectorAll("[data-task-list][data-reorder-url]").forEach(list => {
  let draggedRow = null;
  let previousOrder = [];
  const hint = list.querySelector(".reorder-hint");

  list.addEventListener("dragstart", event => {
    if (!event.target.closest(".task-drag-handle")) {
      event.preventDefault();
      return;
    }
    draggedRow = event.target.closest("[data-task-id]");
    previousOrder = [...list.querySelectorAll("[data-task-id]")];
    if (draggedRow) {
      draggedRow.classList.add("is-dragging");
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", draggedRow.dataset.taskId);
    }
  });

  list.addEventListener("dragover", event => {
    if (!draggedRow) return;
    event.preventDefault();
    const target = event.target.closest("[data-task-id]");
    if (!target || target === draggedRow) return;
    const bounds = target.getBoundingClientRect();
    const insertAfter = event.clientY > bounds.top + bounds.height / 2;
    list.insertBefore(draggedRow, insertAfter ? target.nextElementSibling : target);
  });

  list.addEventListener("drop", async event => {
    if (!draggedRow) return;
    event.preventDefault();
    const movedRow = draggedRow;
    const original = [...previousOrder];
    draggedRow = null;
    const taskIds = [...list.querySelectorAll("[data-task-id]")].map(row => Number(row.dataset.taskId));
    try {
      const response = await fetch(list.dataset.reorderUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify({ task_ids: taskIds })
      });
      if (!response.ok) throw new Error("Order could not be saved");
      if (hint) {
        hint.textContent = "Order saved";
        window.setTimeout(() => { hint.textContent = "Drag the grip to set your task order"; }, 1800);
      }
    } catch (error) {
      original.forEach(row => list.appendChild(row));
      if (hint) hint.textContent = "Could not save the order. Try again.";
    } finally {
      movedRow.classList.remove("is-dragging");
    }
  });

  list.addEventListener("dragend", () => {
    draggedRow?.classList.remove("is-dragging");
    draggedRow = null;
  });
});
