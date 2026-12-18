(() => {
  const themeButton = document.querySelector("[data-theme-toggle]");
  const themeIcon = document.querySelector("[data-theme-icon]");
  const applyTheme = theme => {
    const selected = theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = selected;
    try { localStorage.setItem("yourstruly-theme", selected); } catch (error) {}
    if (themeButton) {
      const next = selected === "dark" ? "light" : "dark";
      themeButton.setAttribute("aria-label", `Switch to ${next} mode`);
      themeButton.setAttribute("title", `Switch to ${next} mode`);
      themeButton.setAttribute("aria-pressed", String(selected === "dark"));
      if (themeIcon) themeIcon.textContent = selected === "dark" ? "☀" : "☾";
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
  const secondsInput = document.querySelector('input[name="duration_secs"]');
  const updateMode = () => {
    const mode = document.querySelector('input[name="mode"]:checked')?.value || "stopwatch";
    if (fields) fields.hidden = mode !== "countdown";
    if (idle) {
      const hours = Math.max(0, Number(hoursInput?.value || 0));
      const minutes = Math.max(0, Number(minutesInput?.value || 0));
      const seconds = Math.max(0, Number(secondsInput?.value || 0));
      idle.textContent = mode === "countdown" ? formatTime(hours * 3600 + minutes * 60 + seconds) : "00:00:00";
    }
    if (idleProgress) idleProgress.hidden = mode !== "countdown";
    if (idleProgressFill) idleProgressFill.style.width = "0%";
  };
  radios.forEach(radio => radio.addEventListener("change", updateMode));
  [hoursInput, minutesInput, secondsInput].forEach(input => input?.addEventListener("input", updateMode));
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
      const seconds = Number(form.elements.duration_secs.value || 0);
      const total = hours * 3600 + minutes * 60 + seconds;
      if (!Number.isInteger(hours) || !Number.isInteger(minutes) || !Number.isInteger(seconds) || hours < 0 || hours > 23 || minutes < 0 || minutes > 59 || seconds < 0 || seconds > 59 || total < 1 || total > 86400) {
        event.preventDefault();
        window.alert("Choose a countdown between 1 second and 24 hours.");
      }
    }
  });
})();


document.querySelectorAll("[data-delete-session]").forEach(form => {
  form.addEventListener("submit", event => {
    if (!window.confirm("Delete this focus session from your history?")) event.preventDefault();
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
    const updateTaskProgress = () => {
      const panel = document.querySelector(".task-list-panel");
      const list = panel?.querySelector(".task-list-items");
      const rows = list ? [...list.querySelectorAll(".task-list-item")] : [];
      const completed = rows.filter(item => item.querySelector(".check-circle.is-checked")).length;
      const count = panel?.querySelector(".task-progress-overview b");
      const bar = panel?.querySelector(".task-progress-track");
      const fill = bar?.querySelector("i");
      if (count) count.textContent = `${completed}/${rows.length}`;
      if (bar) {
        bar.setAttribute("aria-valuemax", String(Math.max(rows.length, 1)));
        bar.setAttribute("aria-valuenow", String(completed));
      }
      if (fill) fill.style.width = `${rows.length ? Math.round(completed / rows.length * 100) : 0}%`;
    };
    const setDone = done => {
      button.classList.toggle("is-checked", done);
      button.setAttribute("aria-pressed", String(done));
      button.setAttribute("aria-label", `${done ? "Reopen" : "Complete"} ${title}`);
      button.textContent = done ? "✓" : "";
      row.classList.toggle("is-done", done);
      titleNode?.classList.toggle("strike", done);
      const status = row.querySelector(".expanded-entry-copy small");
      if (status) status.textContent = done ? "Completed" : "To do";
      updateTaskProgress();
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
