/* Koorii Koorii — Interactive Frontend Logic */

(() => {
  "use strict";

  const HISTORY_KEY = "koorii_koorii_history_v1";
  const THEME_KEY = "koorii_koorii_theme_v1";

  const state = {
    curriculum: null,
    subject: "math",
    grade: 1,
    topic: "__all__",
    size: 3,
    untimed: false,
    gameActive: false,
    gamePaused: false,
    isGraded: false,
    problems: [],
    userGrid: [],
    evalGrid: [],
    focused: { row: 0, col: 0 },
    activeCell: null,
    totalSeconds: 60,
    remainingSeconds: 60,
    elapsedSeconds: 0,
    timerId: null,
    lastScore: null,
    bestAccuracy: null,
    lastSolverRows: [],
  };

  const $ = (id) => document.getElementById(id);

  const els = {
    html: document.documentElement,
    logoStopStart: $("logoStopStart"),
    stageBadge: $("stageBadge"),
    subtitleText: $("subtitleText"),
    answeredStat: $("answeredStat"),
    scoreStat: $("scoreStat"),
    bestStat: $("bestStat"),
    themeToggle: $("themeToggle"),
    themeIcon: $("themeIcon"),
    subjectSelect: $("subjectSelect"),
    gradeSelect: $("gradeSelect"),
    topicSelect: $("topicSelect"),
    sizeSelect: $("sizeSelect"),
    timerLabel: $("timerLabel"),
    timerValue: $("timerValue"),
    timerBar: $("timerBar"),
    untimedBtn: $("untimedBtn"),
    pauseBtn: $("pauseBtn"),
    welcomeState: $("welcomeState"),
    welcomeHeading: $("welcomeHeading"),
    welcomeTopics: $("welcomeTopics"),
    welcomeStartBtn: $("welcomeStartBtn"),
    boardGrid: $("boardGrid"),
    newGameBtn: $("newGameBtn"),
    checkBtn: $("checkBtn"),
    solutionsBtn: $("solutionsBtn"),
    clearBtn: $("clearBtn"),
    uploadSolveBtn: $("uploadSolveBtn"),
    saveMenuBtn: $("saveMenuBtn"),
    saveMenu: $("saveMenu"),
    statusBanner: $("statusBanner"),
    statusDot: $("statusDot"),
    statusText: $("statusText"),
    snapshotFileInput: $("snapshotFileInput"),
    // Answer modal
    answerModal: $("answerModal"),
    ansModalTitle: $("ansModalTitle"),
    ansModalExpr: $("ansModalExpr"),
    ansModalTip: $("ansModalTip"),
    answerForm: $("answerForm"),
    answerInput: $("answerInput"),
    answerError: $("answerError"),
    hintBox: $("hintBox"),
    ansHintBtn: $("ansHintBtn"),
    ansClearBtn: $("ansClearBtn"),
    // Result modal
    resultModal: $("resultModal"),
    resultBadge: $("resultBadge"),
    resultVerdict: $("resultVerdict"),
    resultSubtitle: $("resultSubtitle"),
    resScore: $("resScore"),
    resAcc: $("resAcc"),
    resTime: $("resTime"),
    resBar: $("resBar"),
    resSolutionsBtn: $("resSolutionsBtn"),
    resNewGameBtn: $("resNewGameBtn"),
    // Solutions modal
    solutionsModal: $("solutionsModal"),
    solutionsTitle: $("solutionsTitle"),
    solutionsBody: $("solutionsBody"),
    // Solver modal
    solverModal: $("solverModal"),
    solverText: $("solverText"),
    solverFileInput: $("solverFileInput"),
    runSolverBtn: $("runSolverBtn"),
    copySolverBtn: $("copySolverBtn"),
    solverResultsBody: $("solverResultsBody"),
    // History modal
    historyModal: $("historyModal"),
    historyTitle: $("historyTitle"),
    historyBody: $("historyBody"),
    clearHistoryBtn: $("clearHistoryBtn"),
  };

  // ---------- Helpers ----------

  function fmtClock(sec) {
    const s = Math.max(0, Math.floor(sec));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  function fmtNumber(num) {
    if (num === null || num === undefined || Number.isNaN(num)) return "—";
    if (Number.isInteger(num)) return String(num).replace("-", "−");
    const rounded = Math.round(num * 1000) / 1000;
    return String(rounded).replace("-", "−");
  }

  function getSubject(key) {
    return state.curriculum.subjects.find((s) => s.key === key) || state.curriculum.subjects[0];
  }

  function getGradeInfo(subjKey, gradeNum) {
    const s = getSubject(subjKey);
    return s.grades.find((g) => g.grade === gradeNum) || s.grades[0];
  }

  function recommendedSeconds(subjKey, gradeNum, size) {
    const g = getGradeInfo(subjKey, gradeNum);
    const mult = { 2: 0.65, 3: 1.0, 4: 1.45 }[size] || 1.0;
    return Math.max(30, Math.round((g.baseSeconds * mult) / 15) * 15);
  }

  function setStatus(message, tone = "info") {
    const dots = { info: "●", success: "✓", warning: "!", error: "×" };
    els.statusBanner.className = `status-banner tone-${tone}`;
    els.statusDot.textContent = dots[tone] || "●";
    els.statusText.textContent = message;
  }

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function openModal(id) {
    $(id).hidden = false;
  }

  function closeModal(id) {
    $(id).hidden = true;
  }

  function anyModalOpen() {
    return !els.answerModal.hidden || !els.resultModal.hidden || !els.solutionsModal.hidden ||
      !els.solverModal.hidden || !els.historyModal.hidden;
  }

  // ---------- Theme ----------

  function applyTheme(theme) {
    els.html.setAttribute("data-theme", theme);
    els.themeIcon.textContent = theme === "dark" ? "☀️" : "🌙";
    localStorage.setItem(THEME_KEY, theme);
  }

  function applySubjectAccent(subjKey) {
    const s = getSubject(subjKey);
    els.html.style.setProperty("--accent", s.accent);
    els.html.style.setProperty("--accent-soft", s.softBg);
    // Keep softBg legible in dark mode
    if (els.html.getAttribute("data-theme") === "dark") {
      els.html.style.setProperty("--accent-soft", `${s.accent}2E`);
    }
    els.logoStopStart.setAttribute("stop-color", s.accent);
  }

  // ---------- Curriculum Selectors ----------

  function populateSubjects() {
    els.subjectSelect.innerHTML = "";
    for (const s of state.curriculum.subjects) {
      const opt = document.createElement("option");
      opt.value = s.key;
      opt.textContent = `${s.label}  (G${s.minGrade}–${s.maxGrade})`;
      els.subjectSelect.appendChild(opt);
    }
    els.subjectSelect.value = state.subject;
  }

  function populateGrades(subjKey, preferredGrade) {
    const s = getSubject(subjKey);
    const clamped = Math.max(s.minGrade, Math.min(s.maxGrade, preferredGrade ?? s.minGrade));
    els.gradeSelect.innerHTML = "";
    for (const g of s.grades) {
      const opt = document.createElement("option");
      opt.value = String(g.grade);
      opt.textContent = `Grade ${g.grade}  •  ${g.stage}`;
      els.gradeSelect.appendChild(opt);
    }
    els.gradeSelect.value = String(clamped);
    return clamped;
  }

  function populateTopics(subjKey, gradeNum, preferredTopic = "__all__") {
    const g = getGradeInfo(subjKey, gradeNum);
    els.topicSelect.innerHTML = "";
    const allOpt = document.createElement("option");
    allOpt.value = "__all__";
    allOpt.textContent = "All Topics (Mixed)";
    els.topicSelect.appendChild(allOpt);
    for (const t of g.topics) {
      const opt = document.createElement("option");
      opt.value = t;
      opt.textContent = t;
      els.topicSelect.appendChild(opt);
    }
    els.topicSelect.value = g.topics.includes(preferredTopic) ? preferredTopic : "__all__";
  }

  function populateSizes() {
    els.sizeSelect.innerHTML = "";
    for (const sz of state.curriculum.gridSizes) {
      const opt = document.createElement("option");
      opt.value = String(sz);
      opt.textContent = `${sz} × ${sz}`;
      els.sizeSelect.appendChild(opt);
    }
    els.sizeSelect.value = String(state.size);
  }

  function updateHeaderAndWelcome() {
    const sk = els.subjectSelect.value;
    const gn = Number(els.gradeSelect.value);
    const sz = Number(els.sizeSelect.value);
    const s = getSubject(sk);
    const g = getGradeInfo(sk, gn);

    applySubjectAccent(sk);
    els.stageBadge.textContent = `${s.label.toUpperCase()} • ${g.stage.toUpperCase()}`;
    els.subtitleText.textContent = `${s.label} Grade ${gn}: ${g.summary}`;
    els.welcomeHeading.textContent = `${s.label} • Grade ${gn} (${g.stage})`;
    els.welcomeTopics.textContent = g.topics.join("  •  ");

    if (!state.gameActive) {
      if (state.untimed) {
        els.timerLabel.textContent = "Elapsed";
        els.timerValue.textContent = "00:00";
        els.timerValue.className = "timer-value untimed";
        els.timerBar.style.width = "100%";
        els.timerBar.style.backgroundColor = "#818CF8";
      } else {
        els.timerLabel.textContent = "Time Left";
        els.timerValue.textContent = fmtClock(recommendedSeconds(sk, gn, sz));
        els.timerValue.className = "timer-value";
        els.timerBar.style.width = "100%";
        els.timerBar.style.backgroundColor = "#10B981";
      }
    }
  }

  // ---------- Timer ----------

  function stopTimer() {
    if (state.timerId !== null) {
      clearInterval(state.timerId);
      state.timerId = null;
    }
  }

  function renderTimer() {
    if (state.untimed) {
      els.timerLabel.textContent = "Elapsed";
      els.timerValue.textContent = fmtClock(state.elapsedSeconds);
      els.timerValue.className = state.gamePaused ? "timer-value paused" : "timer-value untimed";
      els.timerBar.style.width = "100%";
      els.timerBar.style.backgroundColor = "#818CF8";
      return;
    }
    els.timerLabel.textContent = "Time Left";
    els.timerValue.textContent = fmtClock(state.remainingSeconds);
    const ratio = state.totalSeconds > 0 ? state.remainingSeconds / state.totalSeconds : 0;
    els.timerBar.style.width = `${Math.max(0, ratio * 100)}%`;

    let color = "#10B981";
    if (ratio <= 0.2) color = "#EF4444";
    else if (ratio <= 0.45) color = "#F59E0B";
    els.timerBar.style.backgroundColor = color;

    if (state.gamePaused) {
      els.timerValue.className = "timer-value paused";
    } else if (ratio <= 0.2) {
      els.timerValue.className = "timer-value low";
    } else {
      els.timerValue.className = "timer-value";
    }
  }

  function startTimer() {
    stopTimer();
    renderTimer();
    state.timerId = setInterval(() => {
      if (state.gamePaused || !state.gameActive) return;
      state.elapsedSeconds += 1;
      if (!state.untimed) {
        state.remainingSeconds = Math.max(0, state.remainingSeconds - 1);
      }
      renderTimer();
      if (!state.untimed && state.remainingSeconds <= 0) {
        onTimeUp();
      }
    }, 1000);
  }

  // ---------- Board Rendering ----------

  function updateProgressStat() {
    const total = state.problems.length ? state.size * state.size : 0;
    let answered = 0;
    for (const row of state.userGrid) {
      for (const v of row) {
        if (v !== null && v !== undefined) answered += 1;
      }
    }
    els.answeredStat.textContent = `${answered} / ${total}`;
    els.answeredStat.style.color = total > 0 && answered === total ? "var(--accent)" : "var(--text)";
  }

  function renderBoard() {
    if (!state.problems.length) {
      els.welcomeState.hidden = false;
      els.boardGrid.hidden = true;
      return;
    }
    els.welcomeState.hidden = true;
    els.boardGrid.hidden = false;
    els.boardGrid.className = `board-grid size-${state.size}`;
    els.boardGrid.innerHTML = "";

    for (let i = 0; i < state.size; i += 1) {
      for (let j = 0; j < state.size; j += 1) {
        const prob = state.problems[i][j];
        const userVal = state.userGrid[i]?.[j] ?? null;
        const ev = state.evalGrid[i]?.[j] ?? null;

        const tile = document.createElement("button");
        tile.type = "button";
        tile.className = "tile";
        tile.dataset.row = String(i);
        tile.dataset.col = String(j);

        if (state.focused.row === i && state.focused.col === j && state.gameActive) {
          tile.classList.add("focused");
        }
        if (state.gamePaused) {
          tile.classList.add("masked");
        } else if (ev === true) {
          tile.classList.add("correct");
        } else if (ev === false) {
          tile.classList.add("wrong");
        } else if (userVal !== null) {
          tile.classList.add("answered");
        }

        const isMatrix = prob.expression.includes("det |");
        const badgeHtml = ev === true
          ? `<span class="tile-badge">✓</span>`
          : ev === false
            ? `<span class="tile-badge">×</span>`
            : "";

        let bottomHtml = `<span class="tile-hint-cta">Click to answer</span>`;
        if (userVal !== null) {
          bottomHtml = `<span class="answer-pill">= ${escapeHtml(fmtNumber(userVal))}</span>`;
        }
        if (ev === false) {
          const shortUnit = prob.unit && prob.unit.length <= 4 ? prob.unitSuffix : "";
          const expLine = `<span class="expected-ans">Ans: ${escapeHtml(prob.formattedAnswer + shortUnit)}</span>`;
          bottomHtml = userVal !== null ? bottomHtml + expLine : expLine;
        }

        tile.innerHTML = `
          <div class="tile-top">
            <span class="tile-tag">${escapeHtml(prob.topic)}</span>
            ${badgeHtml}
          </div>
          <div class="tile-expr${isMatrix ? " matrix" : ""}">${state.gamePaused ? "• • •" : escapeHtml(prob.displayExpression)}</div>
          <div class="tile-bottom">${bottomHtml}</div>
        `;

        tile.addEventListener("click", () => openAnswerModal(i, j));
        els.boardGrid.appendChild(tile);
      }
    }
    updateProgressStat();
  }

  // ---------- Game Lifecycle ----------

  async function startNewGame() {
    const subject = els.subjectSelect.value;
    const grade = Number(els.gradeSelect.value);
    const topic = els.topicSelect.value;
    const size = Number(els.sizeSelect.value);

    els.newGameBtn.disabled = true;
    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject, grade, topic, size }),
      });
      const data = await res.json();

      state.subject = data.subject;
      state.grade = data.grade;
      state.topic = data.topic;
      state.size = data.size;
      state.problems = data.problems;
      state.userGrid = Array.from({ length: data.size }, () => Array(data.size).fill(null));
      state.evalGrid = Array.from({ length: data.size }, () => Array(data.size).fill(null));
      state.focused = { row: 0, col: 0 };
      state.totalSeconds = data.recommendedSeconds;
      state.remainingSeconds = data.recommendedSeconds;
      state.elapsedSeconds = 0;
      state.lastScore = null;
      state.isGraded = false;
      state.gamePaused = false;
      state.gameActive = true;

      els.scoreStat.textContent = "—";
      els.scoreStat.style.color = "var(--text)";
      els.pauseBtn.textContent = "Pause";
      els.pauseBtn.disabled = false;
      els.checkBtn.disabled = false;
      els.clearBtn.disabled = false;
      els.solutionsBtn.disabled = true;

      updateHeaderAndWelcome();
      renderBoard();
      startTimer();

      const s = getSubject(state.subject);
      const tLbl = state.topic === "__all__" ? "All Topics" : state.topic;
      const modeLbl = state.untimed ? "untimed practice" : fmtClock(state.totalSeconds);
      setStatus(`${s.label} Grade ${state.grade} (${tLbl}) — ${state.size}×${state.size} board ready (${modeLbl}).`, "info");
    } catch (err) {
      setStatus(`Failed to generate problems: ${err.message}`, "error");
    } finally {
      els.newGameBtn.disabled = false;
    }
  }

  function togglePause() {
    if (!state.gameActive) return;
    state.gamePaused = !state.gamePaused;
    els.pauseBtn.textContent = state.gamePaused ? "Resume" : "Pause";
    renderTimer();
    renderBoard();
    if (state.gamePaused) {
      setStatus("Paused — problems hidden. Press Ctrl+P or Resume to continue.", "warning");
    } else {
      setStatus("Game resumed. Keep going!", "info");
    }
  }

  function clearAnswers() {
    if (!state.gameActive || state.gamePaused) return;
    state.userGrid = Array.from({ length: state.size }, () => Array(state.size).fill(null));
    state.evalGrid = Array.from({ length: state.size }, () => Array(state.size).fill(null));
    state.lastScore = null;
    els.scoreStat.textContent = "—";
    els.scoreStat.style.color = "var(--text)";
    renderBoard();
    setStatus("All answers cleared.", "info");
  }

  async function onTimeUp() {
    state.gameActive = false;
    state.gamePaused = false;
    els.pauseBtn.disabled = true;
    els.checkBtn.disabled = true;
    els.clearBtn.disabled = true;
    await gradeBoard(true);
  }

  async function gradeBoard(fromTimeout = false) {
    if (!state.problems.length || state.gamePaused) return;
    try {
      const res = await fetch("/api/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          problems: state.problems,
          userGrid: state.userGrid,
        }),
      });
      const data = await res.json();
      state.evalGrid = data.results;
      state.lastScore = data.score;
      state.isGraded = true;
      els.solutionsBtn.disabled = false;

      if (data.score === data.total || fromTimeout) {
        stopTimer();
        els.pauseBtn.disabled = true;
      }

      const color = data.score === data.total ? "var(--success)" : data.accuracy >= 50 ? "var(--warning)" : "var(--danger)";
      els.scoreStat.textContent = `${data.score} / ${data.total}`;
      els.scoreStat.style.color = color;

      if (state.bestAccuracy === null || data.accuracy > state.bestAccuracy) {
        state.bestAccuracy = data.accuracy;
        els.bestStat.textContent = `${Math.round(data.accuracy)}%`;
        els.bestStat.style.color = "var(--accent)";
      }

      renderBoard();

      const s = getSubject(state.subject);
      if (fromTimeout) {
        setStatus(`Time's up! Final score: ${data.score}/${data.total}. Click Solutions to review worked steps.`, "error");
      } else if (data.score === data.total) {
        setStatus(`Perfect ${s.label} Grade ${state.grade} run! ${data.score}/${data.total} in ${fmtClock(state.elapsedSeconds)}.`, "success");
      } else {
        setStatus(`${s.label} Grade ${state.grade}: ${data.score}/${data.total} (${Math.round(data.accuracy)}%). Click Solutions for worked steps.`, "warning");
      }

      showResultModal(data);
    } catch (err) {
      setStatus(`Error checking answers: ${err.message}`, "error");
    }
  }

  // ---------- Answer Modal ----------

  function openAnswerModal(row, col) {
    if (!state.gameActive || state.gamePaused) return;
    state.focused = { row, col };
    state.activeCell = { row, col };
    const prob = state.problems[row][col];
    const s = getSubject(state.subject);

    els.ansModalTitle.textContent = `${s.label.toUpperCase()} • GRADE ${state.grade} • ${prob.topic.toUpperCase()}`;
    els.ansModalExpr.textContent = prob.displayExpression;
    els.ansModalExpr.className = `modal-expr${prob.expression.includes("det |") ? " matrix" : ""}`;
    els.ansModalTip.textContent = prob.unit
      ? `Expected unit: ${prob.unit} • Enter number only (e.g. 12, −2.5, or 3/4).`
      : "Accepts integers, decimals (−2.5), and fractions (3/4).";

    const cur = state.userGrid[row][col];
    els.answerInput.value = cur !== null ? String(cur) : "";
    els.answerError.textContent = "";
    els.hintBox.hidden = true;
    els.hintBox.textContent = `Hint: ${prob.hint}`;
    els.ansHintBtn.textContent = "Show Hint";
    els.ansHintBtn.disabled = !prob.hint;

    renderBoard();
    openModal("answerModal");
    setTimeout(() => {
      els.answerInput.focus();
      els.answerInput.select();
    }, 20);
  }

  async function submitAnswer(event) {
    event.preventDefault();
    if (!state.activeCell) return;
    const { row, col } = state.activeCell;
    const raw = els.answerInput.value.trim();

    try {
      const res = await fetch("/api/parse-answer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ value: raw }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        els.answerError.textContent = data.error || "Please enter a valid number.";
        els.answerInput.select();
        return;
      }
      state.userGrid[row][col] = data.cleared ? null : data.value;
      state.evalGrid[row][col] = null;
      closeModal("answerModal");
      renderBoard();
    } catch {
      els.answerError.textContent = "Could not validate answer. Please try again.";
    }
  }

  // ---------- Result & Solutions Modals ----------

  function showResultModal(data) {
    const s = getSubject(state.subject);
    const g = getGradeInfo(state.subject, state.grade);
    const palette = {
      success: ["#10B981", "rgba(16,185,129,0.14)"],
      accent: [s.accent, `${s.accent}1F`],
      warning: ["#D97706", "rgba(245,158,11,0.14)"],
      error: ["#DC2626", "rgba(239,68,68,0.14)"],
    }[data.tone] || ["#4F46E5", "rgba(79,70,229,0.14)"];

    els.resultBadge.textContent = data.gradeLetter;
    els.resultBadge.style.color = palette[0];
    els.resultBadge.style.borderColor = palette[0];
    els.resultBadge.style.backgroundColor = palette[1];
    els.resultVerdict.textContent = data.verdict;
    els.resultSubtitle.textContent = `${s.label} • Grade ${state.grade} (${g.stage}) • ${fmtClock(state.elapsedSeconds)}`;
    els.resScore.textContent = `${data.score} / ${data.total}`;
    els.resAcc.textContent = `${Math.round(data.accuracy)}%`;
    els.resTime.textContent = fmtClock(state.elapsedSeconds);
    els.resBar.style.width = `${data.accuracy}%`;
    els.resBar.style.backgroundColor = palette[0];
    openModal("resultModal");
  }

  function showSolutionsModal() {
    if (!state.problems.length) return;
    const s = getSubject(state.subject);
    let okCount = 0;
    const rowsHtml = [];

    for (let i = 0; i < state.size; i += 1) {
      for (let j = 0; j < state.size; j += 1) {
        const p = state.problems[i][j];
        const uVal = state.userGrid[i][j];
        const isOk = state.evalGrid[i][j] === true;
        if (isOk) okCount += 1;
        const prettyExpr = p.displayExpression.includes("det |")
          ? p.displayExpression.replace(/\s*\n\s*/g, " ; ")
          : p.displayExpression.replace(/\n/g, "  ");
        const uText = uVal !== null ? `${fmtNumber(uVal)}${p.unitSuffix}` : "—";
        const cText = `${p.formattedAnswer}${p.unitSuffix}`;

        rowsHtml.push(`
          <tr>
            <td>${escapeHtml(p.topic)}</td>
            <td class="cell-mono">${escapeHtml(prettyExpr)}</td>
            <td class="center ${isOk ? "cell-ok" : "cell-bad"}">${escapeHtml(uText)}</td>
            <td class="center cell-ok">${escapeHtml(cText)}</td>
            <td>${escapeHtml(p.solution)}</td>
          </tr>
        `);
      }
    }

    els.solutionsTitle.textContent = `${s.label} • Grade ${state.grade} • Step-by-Step Solutions (${okCount} / ${state.size * state.size} correct)`;
    els.solutionsBody.innerHTML = rowsHtml.join("");
    openModal("solutionsModal");
  }

  // ---------- Upload & Solve Modal ----------

  async function runSolver(fileObj = null) {
    try {
      let res;
      if (fileObj) {
        const fd = new FormData();
        fd.append("file", fileObj);
        res = await fetch("/api/solve-file", { method: "POST", body: fd });
      } else {
        res = await fetch("/api/solve-file", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ content: els.solverText.value }),
        });
      }
      const data = await res.json();
      if (!data.ok) {
        setStatus(data.error || "Failed to process file.", "error");
        return;
      }
      if (fileObj) els.solverText.value = data.content;
      state.lastSolverRows = data.results;
      els.copySolverBtn.disabled = data.results.length === 0;

      if (!data.results.length) {
        els.solverResultsBody.innerHTML = `<tr><td colspan="3" class="empty-cell">No math expressions detected.</td></tr>`;
        return;
      }
      els.solverResultsBody.innerHTML = data.results.map((r) => `
        <tr>
          <td class="cell-mono">${escapeHtml(r.expression)}</td>
          <td class="right cell-mono"><strong>${escapeHtml(r.formattedResult)}</strong></td>
          <td class="${r.ok ? "cell-ok" : "cell-bad"}">${escapeHtml(r.status)}</td>
        </tr>
      `).join("");
      setStatus(`Processed '${data.filename}' — ${data.results.length} expression(s) evaluated.`, "success");
    } catch (err) {
      setStatus(`Solver error: ${err.message}`, "error");
    }
  }

  // ---------- Persistence (localStorage + JSON/TXT) ----------

  function loadHistory() {
    try {
      return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveHistory(list) {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(-50)));
  }

  function buildSnapshotObject() {
    return {
      timestamp: new Date().toISOString(),
      subject: state.subject,
      grade: state.grade,
      level: `${state.subject}_grade_${state.grade}`,
      topic: state.topic,
      size: state.size,
      expressions: state.problems.map((r) => r.map((p) => p.expression)),
      answers: state.problems.map((r) => r.map((p) => p.answer)),
      user_grid: state.userGrid.map((r) => [...r]),
      topics: state.problems.map((r) => r.map((p) => p.topic)),
      hints: state.problems.map((r) => r.map((p) => p.hint)),
      solutions: state.problems.map((r) => r.map((p) => p.solution)),
      units: state.problems.map((r) => r.map((p) => p.unit || "")),
      score: state.lastScore,
      elapsed_seconds: state.elapsedSeconds,
    };
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function saveSnapshotToBrowser() {
    if (!state.problems.length) {
      setStatus("Start a new game first before saving a snapshot.", "warning");
      return;
    }
    const list = loadHistory();
    list.push(buildSnapshotObject());
    saveHistory(list);
    setStatus(`Saved ${getSubject(state.subject).label} Grade ${state.grade} snapshot #${list.length} to browser storage.`, "success");
  }

  function exportJson() {
    if (!state.problems.length) {
      setStatus("Start a new game first before exporting.", "warning");
      return;
    }
    const snap = buildSnapshotObject();
    const stamp = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, "");
    downloadFile(`koorii_${state.subject}_grade${state.grade}_${stamp}.json`, JSON.stringify(snap, null, 2), "application/json");
    setStatus("Snapshot exported as JSON.", "success");
  }

  async function exportTxt() {
    if (!state.problems.length) {
      setStatus("Start a new game first before exporting.", "warning");
      return;
    }
    const res = await fetch("/api/export-txt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildSnapshotObject()),
    });
    const data = await res.json();
    if (data.ok) {
      downloadFile(data.filename, data.text, "text/plain;charset=utf-8");
      setStatus(`Exported '${data.filename}'.`, "success");
    }
  }

  async function restoreSnapshot(rawSnap) {
    try {
      const res = await fetch("/api/parse-snapshot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ snapshot: rawSnap }),
      });
      const data = await res.json();
      if (!data.ok) {
        setStatus(data.error || "Invalid snapshot file.", "error");
        return;
      }
      const s = data.snapshot;
      state.subject = s.subject;
      state.grade = s.grade;
      state.topic = s.topic;
      state.size = s.size;
      state.problems = s.problems;
      state.userGrid = s.userGrid;
      state.evalGrid = Array.from({ length: s.size }, () => Array(s.size).fill(null));
      state.lastScore = s.score ?? null;
      state.elapsedSeconds = s.elapsedSeconds ?? 0;
      state.totalSeconds = s.recommendedSeconds;
      state.remainingSeconds = Math.max(0, s.recommendedSeconds - state.elapsedSeconds);
      state.isGraded = s.score !== null && s.score !== undefined;
      state.gameActive = true;
      state.gamePaused = false;
      state.focused = { row: 0, col: 0 };

      els.subjectSelect.value = state.subject;
      populateGrades(state.subject, state.grade);
      populateTopics(state.subject, state.grade, state.topic);
      els.sizeSelect.value = String(state.size);

      els.pauseBtn.textContent = "Pause";
      els.pauseBtn.disabled = false;
      els.checkBtn.disabled = false;
      els.clearBtn.disabled = false;
      els.solutionsBtn.disabled = !state.isGraded;
      els.scoreStat.textContent = state.lastScore !== null ? `${state.lastScore} / ${state.size * state.size}` : "—";

      updateHeaderAndWelcome();
      renderBoard();
      startTimer();
      setStatus(`Loaded ${getSubject(state.subject).label} Grade ${state.grade} snapshot.`, "success");
    } catch (err) {
      setStatus(`Could not load snapshot: ${err.message}`, "error");
    }
  }

  function renderHistoryModal() {
    const list = loadHistory();
    els.historyTitle.textContent = `Session History (${list.length})`;
    if (!list.length) {
      els.historyBody.innerHTML = `<tr><td colspan="7" class="empty-cell">No snapshots saved yet. Use Save &amp; History → Save Snapshot to Browser.</td></tr>`;
      els.clearHistoryBtn.disabled = true;
      openModal("historyModal");
      return;
    }
    els.clearHistoryBtn.disabled = false;
    els.historyBody.innerHTML = list.map((snap, idx) => {
      const revIdx = list.length - 1 - idx;
      const item = list[revIdx];
      const sLabel = getSubject(item.subject || "math").label;
      const tLabel = !item.topic || item.topic === "__all__" ? "All Topics" : item.topic;
      const dt = new Date(item.timestamp);
      const when = Number.isNaN(dt.getTime()) ? item.timestamp : dt.toLocaleString();
      const scoreTxt = item.score !== null && item.score !== undefined ? `${item.score}/${item.size * item.size}` : "In progress";
      return `
        <tr>
          <td>${escapeHtml(when)}</td>
          <td>${escapeHtml(sLabel)}</td>
          <td>Grade ${escapeHtml(item.grade)}</td>
          <td>${escapeHtml(tLabel)}</td>
          <td>${item.size}×${item.size}</td>
          <td>${escapeHtml(scoreTxt)}</td>
          <td class="right">
            <button type="button" class="btn btn-xs btn-primary" data-restore="${revIdx}">Restore</button>
            <button type="button" class="btn btn-xs" data-delete="${revIdx}">Delete</button>
          </td>
        </tr>
      `;
    }).join("");

    els.historyBody.querySelectorAll("[data-restore]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.restore);
        closeModal("historyModal");
        restoreSnapshot(loadHistory()[idx]);
      });
    });
    els.historyBody.querySelectorAll("[data-delete]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.delete);
        const updated = loadHistory();
        updated.splice(idx, 1);
        saveHistory(updated);
        renderHistoryModal();
      });
    });
    openModal("historyModal");
  }

  // ---------- Event Binding ----------

  function bindEvents() {
    els.themeToggle.addEventListener("click", () => {
      const next = els.html.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
      applySubjectAccent(els.subjectSelect.value);
    });

    els.subjectSelect.addEventListener("change", () => {
      const nextSubj = els.subjectSelect.value;
      const prevGrade = Number(els.gradeSelect.value);
      const clamped = populateGrades(nextSubj, prevGrade);
      populateTopics(nextSubj, clamped);
      updateHeaderAndWelcome();
      const s = getSubject(nextSubj);
      if (nextSubj !== "math" && prevGrade < 7) {
        setStatus(`${s.label} is available for Grades 7–12 — switched to Grade ${clamped}.`, "info");
      } else {
        setStatus(`${s.label} Grade ${clamped} selected — ${getGradeInfo(nextSubj, clamped).summary}.`, "info");
      }
    });

    els.gradeSelect.addEventListener("change", () => {
      populateTopics(els.subjectSelect.value, Number(els.gradeSelect.value));
      updateHeaderAndWelcome();
    });

    els.sizeSelect.addEventListener("change", updateHeaderAndWelcome);

    els.untimedBtn.addEventListener("click", () => {
      state.untimed = !state.untimed;
      els.untimedBtn.classList.toggle("active", state.untimed);
      els.untimedBtn.setAttribute("aria-pressed", String(state.untimed));
      updateHeaderAndWelcome();
      if (state.gameActive) renderTimer();
    });

    els.pauseBtn.addEventListener("click", togglePause);
    els.welcomeStartBtn.addEventListener("click", startNewGame);
    els.newGameBtn.addEventListener("click", startNewGame);
    els.checkBtn.addEventListener("click", () => gradeBoard(false));
    els.solutionsBtn.addEventListener("click", showSolutionsModal);
    els.clearBtn.addEventListener("click", clearAnswers);
    els.uploadSolveBtn.addEventListener("click", () => openModal("solverModal"));

    // Save menu dropdown
    els.saveMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const opening = els.saveMenu.hidden;
      els.saveMenu.hidden = !opening;
      els.saveMenuBtn.setAttribute("aria-expanded", String(opening));
    });
    document.addEventListener("click", () => {
      els.saveMenu.hidden = true;
      els.saveMenuBtn.setAttribute("aria-expanded", "false");
    });
    els.saveMenu.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-action]");
      if (!btn) return;
      els.saveMenu.hidden = true;
      const action = btn.dataset.action;
      if (action === "save-memory") saveSnapshotToBrowser();
      else if (action === "export-json") exportJson();
      else if (action === "export-txt") exportTxt();
      else if (action === "load-json") els.snapshotFileInput.click();
      else if (action === "view-history") renderHistoryModal();
    });

    els.snapshotFileInput.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        await restoreSnapshot(parsed);
      } catch {
        setStatus("Could not parse the selected JSON snapshot file.", "error");
      }
      e.target.value = "";
    });

    // Answer modal
    els.answerForm.addEventListener("submit", submitAnswer);
    els.ansClearBtn.addEventListener("click", () => {
      if (!state.activeCell) return;
      state.userGrid[state.activeCell.row][state.activeCell.col] = null;
      state.evalGrid[state.activeCell.row][state.activeCell.col] = null;
      closeModal("answerModal");
      renderBoard();
    });
    els.ansHintBtn.addEventListener("click", () => {
      const open = els.hintBox.hidden;
      els.hintBox.hidden = !open;
      els.ansHintBtn.textContent = open ? "Hide Hint" : "Show Hint";
    });

    // Result modal actions
    els.resSolutionsBtn.addEventListener("click", () => {
      closeModal("resultModal");
      showSolutionsModal();
    });
    els.resNewGameBtn.addEventListener("click", () => {
      closeModal("resultModal");
      startNewGame();
    });

    // Solver modal
    els.runSolverBtn.addEventListener("click", () => runSolver(null));
    els.solverFileInput.addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (f) runSolver(f);
      e.target.value = "";
    });
    els.copySolverBtn.addEventListener("click", async () => {
      const text = state.lastSolverRows
        .map((r) => (r.ok ? `${r.rawExpression} = ${r.formattedResult}` : `${r.rawExpression} [Error: ${r.status}]`))
        .join("\n");
      await navigator.clipboard.writeText(text);
      setStatus("Solved results copied to clipboard.", "success");
    });

    // History clear
    els.clearHistoryBtn.addEventListener("click", () => {
      localStorage.removeItem(HISTORY_KEY);
      renderHistoryModal();
      setStatus("Browser history cleared.", "info");
    });

    // Close modals via [data-close] or backdrop click
    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", () => closeModal(btn.dataset.close));
    });
    document.querySelectorAll(".modal-backdrop").forEach((bd) => {
      bd.addEventListener("click", (e) => {
        if (e.target === bd) bd.hidden = true;
      });
    });

    // Keyboard shortcuts & arrow navigation
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-backdrop").forEach((bd) => { bd.hidden = true; });
        els.saveMenu.hidden = true;
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "n") {
        e.preventDefault();
        startNewGame();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        if (state.gameActive) gradeBoard(false);
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "p") {
        e.preventDefault();
        togglePause();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "l") {
        e.preventDefault();
        clearAnswers();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        exportJson();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "o") {
        e.preventDefault();
        els.snapshotFileInput.click();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "u") {
        e.preventDefault();
        openModal("solverModal");
        return;
      }

      if (anyModalOpen() || !state.gameActive || state.gamePaused) return;
      const tag = document.activeElement?.tagName;
      if (tag === "SELECT" || tag === "INPUT" || tag === "TEXTAREA") return;

      const { row, col } = state.focused;
      const n = state.size;
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        state.focused = { row, col: (col - 1 + n) % n };
        renderBoard();
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        state.focused = { row, col: (col + 1) % n };
        renderBoard();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        state.focused = { row: (row - 1 + n) % n, col };
        renderBoard();
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        state.focused = { row: (row + 1) % n, col };
        renderBoard();
      } else if (e.key === "Enter") {
        e.preventDefault();
        openAnswerModal(row, col);
      } else if (e.key === "Backspace" || e.key === "Delete") {
        e.preventDefault();
        state.userGrid[row][col] = null;
        state.evalGrid[row][col] = null;
        renderBoard();
      }
    });
  }

  // ---------- Init ----------

  async function init() {
    const savedTheme = localStorage.getItem(THEME_KEY) || "light";
    applyTheme(savedTheme);

    try {
      const res = await fetch("/api/curriculum");
      state.curriculum = await res.json();
      populateSubjects();
      populateGrades(state.subject, state.grade);
      populateTopics(state.subject, state.grade);
      populateSizes();
      updateHeaderAndWelcome();
      bindEvents();
    } catch (err) {
      setStatus(`Failed to load curriculum API: ${err.message}`, "error");
    }
  }

  init();
})();
