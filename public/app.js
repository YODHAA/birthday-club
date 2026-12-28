(() => {
  const MONTHS = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];
  const MONTHS_SHORT = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const QUICK_EMOJIS = ["🎉", "🎂", "🥳", "❤️", "🔥", "🎈", "🍰", "🙌"];

  const now = new Date();
  const state = {
    session: null,
    selectedMonth: now.getMonth() + 1,
    selectedYear: now.getFullYear(),
    dashboard: null,
    jokeIndex: 0,
    loginMode: "member",
    deferredInstallPrompt: null,
  };

  // ---------- Helpers ----------
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatMoney(amount, symbol) {
    const sym = symbol || (state.dashboard?.payment_config?.currency_symbol) || "₹";
    const num = Number(amount || 0);
    return `${sym}${num.toLocaleString("en-IN", { minimumFractionDigits: num % 1 === 0 ? 0 : 2, maximumFractionDigits: 2 })}`;
  }

  function toast(msg, type = "info") {
    const container = $("#toast-container");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3600);
  }

  async function api(url, options = {}) {
    const opts = {
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    };
    if (opts.body && typeof opts.body !== "string") {
      opts.body = JSON.stringify(opts.body);
    }
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  // ---------- PWA Setup ----------
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    state.deferredInstallPrompt = e;
    $("#install-pwa-btn").classList.remove("hidden");
  });
  $("#install-pwa-btn").addEventListener("click", async () => {
    if (!state.deferredInstallPrompt) return;
    state.deferredInstallPrompt.prompt();
    await state.deferredInstallPrompt.userChoice;
    state.deferredInstallPrompt = null;
    $("#install-pwa-btn").classList.add("hidden");
  });

  // ---------- Interactive Festive Background ----------
  function initInteractiveBackground() {
    const canvas = $("#bg-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let enabled = localStorage.getItem("bday_bg_fx") !== "off" && !reducedMotion;

    const palette = ["#ff5c77", "#ff8a4c", "#fbbf24", "#34d399", "#818cf8", "#f472b6", "#38bdf8"];
    const popEmojis = ["🎉", "🎂", "✨", "🎈", "🥳", "💖"];
    let width = 0, height = 0, dpr = 1;
    const mouse = { x: -9999, y: -9999, active: false };

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize);

    const orbCount = Math.min(28, Math.max(14, Math.floor(window.innerWidth / 55)));
    const floaters = Array.from({ length: orbCount }, (_, i) => ({
      kind: i % 5 === 0 ? "balloon" : i % 3 === 0 ? "ribbon" : "orb",
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 0.45,
      vy: -(0.22 + Math.random() * 0.48),
      size: i % 5 === 0 ? 15 + Math.random() * 10 : i % 3 === 0 ? 6 + Math.random() * 6 : 8 + Math.random() * 18,
      color: palette[i % palette.length],
      alpha: i % 5 === 0 ? 0.28 : i % 3 === 0 ? 0.36 : 0.16,
      rot: Math.random() * Math.PI * 2,
      vrot: (Math.random() - 0.5) * 0.03,
      phase: Math.random() * Math.PI * 2,
    }));

    const bursts = [];

    function spawnSparkle(x, y) {
      if (bursts.length > 140) return;
      bursts.push({
        type: "spark",
        x, y,
        vx: (Math.random() - 0.5) * 2.2,
        vy: (Math.random() - 0.5) * 2.2 - 0.6,
        size: 2.5 + Math.random() * 3.5,
        color: palette[Math.floor(Math.random() * palette.length)],
        life: 1,
        decay: 0.028 + Math.random() * 0.02,
      });
    }

    function spawnClickPop(x, y) {
      for (let i = 0; i < 14; i++) {
        const angle = (Math.PI * 2 * i) / 14 + Math.random() * 0.3;
        const speed = 2 + Math.random() * 3.8;
        bursts.push({
          type: "spark",
          x, y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - 1.2,
          size: 3.5 + Math.random() * 4,
          color: palette[Math.floor(Math.random() * palette.length)],
          life: 1,
          decay: 0.02 + Math.random() * 0.015,
        });
      }
      bursts.push({
        type: "emoji",
        emoji: popEmojis[Math.floor(Math.random() * popEmojis.length)],
        x, y,
        vx: (Math.random() - 0.5) * 1.2,
        vy: -2.2 - Math.random() * 1.2,
        life: 1,
        decay: 0.018,
      });
    }

    let lastTrail = 0;
    window.addEventListener("pointermove", (e) => {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      mouse.active = true;
      if (!enabled) return;
      const nowMs = performance.now();
      if (nowMs - lastTrail > 36) {
        spawnSparkle(e.clientX, e.clientY);
        lastTrail = nowMs;
      }
    }, { passive: true });

    window.addEventListener("pointerleave", () => { mouse.active = false; });

    window.addEventListener("pointerdown", (e) => {
      if (!enabled) return;
      // Trigger festive pop when clicking open background or non-input areas
      if (e.target.closest("input, textarea, select")) return;
      spawnClickPop(e.clientX, e.clientY);
    }, { passive: true });

    const toggleBtn = $("#toggle-bg-btn");
    function syncToggleUI() {
      if (toggleBtn) {
        toggleBtn.textContent = enabled ? "✨ FX: On" : "✨ FX: Off";
        toggleBtn.style.opacity = enabled ? "1" : "0.65";
      }
      if (!enabled) ctx.clearRect(0, 0, width, height);
    }
    syncToggleUI();
    if (toggleBtn) {
      toggleBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        enabled = !enabled;
        localStorage.setItem("bday_bg_fx", enabled ? "on" : "off");
        syncToggleUI();
        if (enabled) spawnClickPop(window.innerWidth / 2, 120);
      });
    }

    function drawFrame(t) {
      if (enabled && !document.hidden) {
        ctx.clearRect(0, 0, width, height);

        // Soft cursor glow halo
        if (mouse.active) {
          const grad = ctx.createRadialGradient(mouse.x, mouse.y, 4, mouse.x, mouse.y, 140);
          grad.addColorStop(0, "rgba(255, 92, 119, 0.13)");
          grad.addColorStop(0.5, "rgba(255, 138, 76, 0.06)");
          grad.addColorStop(1, "rgba(255, 255, 255, 0)");
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.arc(mouse.x, mouse.y, 140, 0, Math.PI * 2);
          ctx.fill();
        }

        // Update & draw floating orbs, ribbons, and balloons
        for (const p of floaters) {
          const sway = Math.sin(t * 0.0012 + p.phase) * 0.35;
          p.x += p.vx + sway;
          p.y += p.vy;
          p.rot += p.vrot;

          // Interactive gentle swirl / repulsion near pointer
          if (mouse.active) {
            const dx = p.x - mouse.x;
            const dy = p.y - mouse.y;
            const distSq = dx * dx + dy * dy;
            if (distSq < 150 * 150 && distSq > 1) {
              const dist = Math.sqrt(distSq);
              const force = (150 - dist) / 150;
              p.x += (dx / dist) * force * 2.4;
              p.y += (dy / dist) * force * 2.4;
            }
          }

          if (p.y < -40) { p.y = height + 35; p.x = Math.random() * width; }
          if (p.x < -40) p.x = width + 35;
          if (p.x > width + 40) p.x = -35;

          ctx.save();
          ctx.globalAlpha = p.alpha;
          ctx.translate(p.x, p.y);
          ctx.fillStyle = p.color;

          if (p.kind === "balloon") {
            ctx.beginPath();
            ctx.ellipse(0, 0, p.size * 0.78, p.size, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = p.color;
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            ctx.moveTo(0, p.size);
            ctx.quadraticCurveTo(4, p.size + 10, -2, p.size + 20);
            ctx.stroke();
          } else if (p.kind === "ribbon") {
            ctx.rotate(p.rot);
            ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
          } else {
            ctx.beginPath();
            ctx.arc(0, 0, p.size, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        }

        // Update & draw interactive pointer sparkles and click pop bursts
        for (let i = bursts.length - 1; i >= 0; i--) {
          const b = bursts[i];
          b.x += b.vx;
          b.y += b.vy;
          if (b.type === "spark") b.vy += 0.06;
          b.life -= b.decay;
          if (b.life <= 0) {
            bursts.splice(i, 1);
            continue;
          }
          ctx.save();
          ctx.globalAlpha = Math.max(0, b.life);
          if (b.type === "emoji") {
            ctx.font = "20px sans-serif";
            ctx.textAlign = "center";
            ctx.fillText(b.emoji, b.x, b.y);
          } else {
            ctx.fillStyle = b.color;
            ctx.beginPath();
            ctx.arc(b.x, b.y, b.size * b.life, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        }
      }
      requestAnimationFrame(drawFrame);
    }
    requestAnimationFrame(drawFrame);
  }

  // ---------- Confetti ----------
  function launchConfetti() {
    const canvas = $("#confetti-canvas");
    const ctx = canvas.getContext("2d");
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const colors = ["#ff5c77", "#ff8a4c", "#fbbf24", "#10b981", "#6366f1", "#ec4899"];
    const pieces = Array.from({ length: 90 }, () => ({
      x: Math.random() * canvas.width,
      y: -20 - Math.random() * 140,
      w: 7 + Math.random() * 6,
      h: 4 + Math.random() * 5,
      color: colors[Math.floor(Math.random() * colors.length)],
      vy: 3 + Math.random() * 4,
      vx: (Math.random() - 0.5) * 3,
      rot: Math.random() * Math.PI * 2,
      vrot: (Math.random() - 0.5) * 0.2,
    }));
    let frame = 0;
    function tick() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (const p of pieces) {
        p.x += p.vx;
        p.y += p.vy;
        p.rot += p.vrot;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
        ctx.restore();
      }
      if (++frame < 120) requestAnimationFrame(tick);
      else ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
    tick();
  }

  // ---------- Auth ----------
  function setLoginMode(mode) {
    state.loginMode = mode;
    $$(".auth-tab").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
    const nameInput = $("#login-name");
    const nameGroup = $("#login-name-group");
    if (mode === "admin") {
      $("#login-passcode-label").textContent = "Admin PIN / Password";
      $("#login-passcode").placeholder = "Enter Admin PIN";
      $("#login-submit-btn").textContent = "Sign In as Admin 🔐";
      nameInput.required = false;
      nameInput.placeholder = "Admin (optional)";
    } else {
      $("#login-passcode-label").textContent = "Shared Team Passcode";
      $("#login-passcode").placeholder = "Enter Team Passcode";
      $("#login-submit-btn").textContent = "Join the Celebration 🎉";
      nameInput.required = true;
      nameInput.placeholder = "e.g. Ananya, Rahul...";
    }
    nameGroup.classList.remove("hidden");
  }

  $$(".auth-tab").forEach((btn) => btn.addEventListener("click", () => setLoginMode(btn.dataset.mode)));

  $("#login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const display_name = $("#login-name").value.trim();
      const passcode = $("#login-passcode").value.trim();
      const res = await api("/api/auth/login", {
        method: "POST",
        body: { mode: state.loginMode, passcode, display_name },
      });
      if (display_name) localStorage.setItem("bday_display_name", display_name);
      $("#login-passcode").value = "";
      state.session = { role: res.role, display_name: res.display_name };
      showApp();
      await loadDashboard();
      toast(`Welcome, ${res.display_name}! 🎉`, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#logout-btn").addEventListener("click", async () => {
    await api("/api/auth/logout", { method: "POST" }).catch(() => {});
    state.session = null;
    showAuth("member");
  });

  $("#switch-admin-btn").addEventListener("click", () => {
    showAuth("admin");
  });

  function showAuth(mode = "member") {
    $("#app-shell").classList.add("hidden");
    $("#auth-screen").classList.remove("hidden");
    const savedName = localStorage.getItem("bday_display_name") || "";
    if (savedName && !$("#login-name").value) $("#login-name").value = savedName;
    setLoginMode(mode);
  }

  function showApp() {
    $("#auth-screen").classList.add("hidden");
    $("#app-shell").classList.remove("hidden");
    const isAdmin = state.session?.role === "admin";
    $$(".admin-only").forEach((el) => el.classList.toggle("hidden", !isAdmin));
    $("#switch-admin-btn").classList.toggle("hidden", isAdmin);
    $("#header-user-badge").textContent = isAdmin
      ? `🔐 Admin (${state.session.display_name})`
      : `👋 Hi, ${state.session.display_name}`;
  }

  // ---------- Tabs ----------
  function switchTab(tabName) {
    $$(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
    $$(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
    $$(".mobile-nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
    if (tabName === "admin" && state.session?.role === "admin") {
      loadAdminSettings();
    }
  }

  $$(".nav-btn, .mobile-nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // ---------- Year & Month Selectors ----------
  function initSelectors() {
    const yearSel = $("#year-select");
    yearSel.innerHTML = "";
    // Automatically select current year and populate from today onwards for the next 2 years (never hardcoded)
    const curY = new Date().getFullYear();
    state.selectedYear = curY;
    for (let y = curY; y <= curY + 2; y++) {
      const opt = document.createElement("option");
      opt.value = y;
      opt.textContent = y;
      if (y === state.selectedYear) opt.selected = true;
      yearSel.appendChild(opt);
    }
    yearSel.addEventListener("change", () => {
      state.selectedYear = Number(yearSel.value);
      loadDashboard();
    });

    // Populate month dropdowns in Admin & Quick-Add forms
    ["#exp-month", "#mem-month", "#qmem-month"].forEach((sel) => {
      const el = $(sel);
      if (!el) return;
      el.innerHTML = MONTHS.slice(1)
        .map((m, i) => `<option value="${i + 1}" ${i + 1 === state.selectedMonth ? "selected" : ""}>${m}</option>`)
        .join("");
    });

    $("#btn-this-month").addEventListener("click", () => {
      state.selectedMonth = now.getMonth() + 1;
      state.selectedYear = now.getFullYear();
      $("#year-select").value = state.selectedYear;
      state.jokeIndex = 0;
      loadDashboard();
    });
    $("#btn-next-month").addEventListener("click", () => {
      const nm = (now.getMonth() + 1) % 12 + 1;
      const ny = now.getMonth() === 11 ? now.getFullYear() + 1 : now.getFullYear();
      state.selectedMonth = nm;
      state.selectedYear = ny;
      $("#year-select").value = state.selectedYear;
      state.jokeIndex = 0;
      loadDashboard();
    });
    $("#jump-next-month-btn").addEventListener("click", () => {
      const nm = (now.getMonth() + 1) % 12 + 1;
      const ny = now.getMonth() === 11 ? now.getFullYear() + 1 : now.getFullYear();
      state.selectedMonth = nm;
      state.selectedYear = ny;
      $("#year-select").value = state.selectedYear;
      state.jokeIndex = 0;
      switchTab("celebrate");
      loadDashboard();
    });
  }

  // ---------- Load & Render Dashboard ----------
  async function loadDashboard() {
    try {
      const data = await api(`/api/dashboard?month=${state.selectedMonth}&year=${state.selectedYear}`);
      state.dashboard = data;
      renderAll(data);
    } catch (err) {
      if (err.message.includes("sign in")) {
        showAuth("member");
      } else {
        toast(err.message, "error");
      }
    }
  }

  function renderAll(d) {
    $("#header-team-name").textContent = d.team_name;
    $("#auth-team-name").textContent = d.team_name;
    document.title = d.team_name;

    renderReminderBanner(d);
    renderMonthPills(d);
    renderSpotlight(d);
    renderJoke(d);
    renderWishes(d);
    renderPolls(d);
    renderFund(d);
    renderDirectory(d);
    if (state.session?.role === "admin") {
      renderAdminPanel(d);
    }
  }

  function renderReminderBanner(d) {
    const banner = $("#next-month-banner");
    const stars = d.upcoming_reminder_stars || [];
    banner.classList.remove("hidden");
    $("#reminder-title").textContent = `🔔 Upcoming Next Month (${d.real_next_month_name}) Birthday Reminder`;
    if (stars.length > 0) {
      const names = stars.map((s) => `${s.avatar_emoji} ${s.name}${s.department ? ` (${s.department})` : ""}`).join("  •  ");
      $("#reminder-names").textContent = `Get ready to celebrate: ${names}`;
    } else {
      $("#reminder-names").textContent = `No birthdays listed for ${d.real_next_month_name} yet — Admin can add team members anytime.`;
    }
  }

  function renderMonthPills(d) {
    const container = $("#month-pills");
    container.innerHTML = "";
    for (let m = 1; m <= 12; m++) {
      const count = d.month_counts[String(m)] || 0;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "month-pill" +
        (m === d.month ? " active" : "") +
        (m === d.current_month && d.year === d.current_year ? " current-month-ring" : "");
      btn.innerHTML = `<span class="m-short">${MONTHS_SHORT[m]}</span><span class="m-count">${count} 🎂</span>`;
      btn.addEventListener("click", () => {
        state.selectedMonth = m;
        state.jokeIndex = 0;
        loadDashboard();
      });
      container.appendChild(btn);
    }
  }

  function renderSpotlight(d) {
    const isCurrent = d.month === d.current_month && d.year === d.current_year;
    $("#spotlight-eyebrow").textContent = isCurrent ? "THIS MONTH'S CELEBRATION" : `${d.month_name.toUpperCase()} ${d.year} SPOTLIGHT`;
    $("#spotlight-title").textContent = `${d.month_name} Birthday Stars 🎂`;

    const list = $("#birthday-stars-list");
    if (d.birthday_stars.length === 0) {
      list.innerHTML = `<div class="empty-stars">No team birthdays in ${esc(d.month_name)} — save your cake appetite for ${esc(d.next_month_name)}! 🍰</div>`;
    } else {
      list.innerHTML = d.birthday_stars
        .map((m) => `
          <div class="star-chip">
            <div class="star-avatar" style="background:${esc(m.avatar_color)}">${esc(m.avatar_emoji)}</div>
            <div>
              <div class="star-name">${esc(m.name)}</div>
              <div class="star-dept">${esc(m.department || "Team Star")}</div>
            </div>
          </div>
        `)
        .join("");
    }

    // Month-wide emoji reactions
    const rxMap = {};
    (d.month_reactions || []).forEach((r) => (rxMap[r.emoji] = r));
    const bar = $("#month-emoji-bar");
    bar.innerHTML = QUICK_EMOJIS.map((em) => {
      const info = rxMap[em] || { count: 0, reacted: false };
      return `<button type="button" class="emoji-pill ${info.reacted ? "reacted" : ""}" data-month-emoji="${em}">${em} <span>${info.count || ""}</span></button>`;
    }).join("");
    bar.querySelectorAll("[data-month-emoji]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api("/api/month-reactions", {
            method: "POST",
            body: { month: d.month, year: d.year, emoji: btn.dataset.monthEmoji },
          });
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    // Update target dropdown in wish form
    const targetSel = $("#wish-target-select");
    targetSel.innerHTML =
      `<option value="">🎉 Everyone celebrating in ${esc(d.month_name)}</option>` +
      d.birthday_stars.map((m) => `<option value="${m.id}">${esc(m.avatar_emoji)} ${esc(m.name)}</option>`).join("");
  }

  function renderJoke(d) {
    const card = $("#joke-card");
    if (d.birthday_stars.length === 0) {
      // Only show monthly birthday joke when a person's birthday falls in that month
      card.classList.add("hidden");
      return;
    }
    card.classList.remove("hidden");
    const jokes = d.jokes || [];
    if (jokes.length === 0) {
      $("#joke-text").textContent = `Happy ${d.month_name}! Add your team's favorite birthday joke for this month!`;
      $("#joke-author").textContent = "";
      return;
    }
    const idx = state.jokeIndex % jokes.length;
    const j = jokes[idx];
    $("#joke-text").textContent = `“${j.text}”`;
    $("#joke-author").textContent = `— ${j.author_name || "Birthday Bot"} (${idx + 1}/${jokes.length})`;
  }

  $("#next-joke-btn").addEventListener("click", () => {
    state.jokeIndex++;
    if (state.dashboard) renderJoke(state.dashboard);
  });

  $("#confetti-btn").addEventListener("click", () => {
    launchConfetti();
    toast("Happy Birthday to our stars! 🎊🎂", "success");
  });

  // ---------- Wishes & Comments ----------
  $$("#wish-emoji-inserts .emoji-insert-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const ta = $("#wish-message");
      ta.value += btn.dataset.emoji;
      ta.focus();
    });
  });

  $("#wish-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = $("#wish-message").value.trim();
    const target_member_id = $("#wish-target-select").value || null;
    if (!message) return;
    try {
      await api("/api/wishes", {
        method: "POST",
        body: { month: state.selectedMonth, year: state.selectedYear, target_member_id, message },
      });
      $("#wish-message").value = "";
      toast("Birthday wish posted! 🎉", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  function renderWishes(d) {
    const wishes = d.wishes || [];
    $("#wish-count-badge").textContent = `${wishes.length} ${wishes.length === 1 ? "wish" : "wishes"}`;
    const list = $("#wishes-list");
    if (wishes.length === 0) {
      list.innerHTML = `<p class="muted-sm" style="text-align:center; padding: 14px;">No wishes yet for ${esc(d.month_name)} ${d.year}. Be the first to send love &amp; emojis! 💌</p>`;
      return;
    }
    const isAdmin = state.session?.role === "admin";
    const wishEmojis = ["❤️", "🎉", "🎂", "😂", "🙌"];
    list.innerHTML = wishes
      .map((w) => {
        const rxMap = {};
        (w.reactions || []).forEach((r) => (rxMap[r.emoji] = r));
        const rxBtns = wishEmojis
          .map((em) => {
            const info = rxMap[em] || { count: 0, reacted: false };
            return `<button type="button" class="wish-rx-btn ${info.reacted ? "reacted" : ""}" data-wish-id="${w.id}" data-emoji="${em}">${em} ${info.count || ""}</button>`;
          })
          .join("");
        const targetTag = w.target_member_name
          ? `<span class="wish-target-tag">For ${esc(w.target_member_name)}</span>`
          : `<span class="wish-target-tag">For ${esc(d.month_name)} Stars</span>`;
        const delBtn = isAdmin
          ? `<button type="button" class="btn btn-xs btn-ghost" data-del-wish="${w.id}" title="Delete wish">🗑️</button>`
          : "";
        return `
          <div class="wish-item">
            <div class="wish-meta">
              <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <span class="wish-author">${esc(w.author_name)}</span>
                ${targetTag}
              </div>
              <div style="display:flex; align-items:center; gap:6px;">
                <span class="muted-sm">${esc(w.created_at.replace("T", " ").slice(0, 16))}</span>
                ${delBtn}
              </div>
            </div>
            <p class="wish-text">${esc(w.message)}</p>
            <div class="wish-reactions">${rxBtns}</div>
          </div>
        `;
      })
      .join("");

    list.querySelectorAll("[data-wish-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api(`/api/wishes/${btn.dataset.wishId}/react`, {
            method: "POST",
            body: { emoji: btn.dataset.emoji },
          });
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    list.querySelectorAll("[data-del-wish]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Delete this wish?")) return;
        try {
          await api(`/api/admin/wishes/${btn.dataset.delWish}`, { method: "DELETE" });
          toast("Wish removed", "success");
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  // ---------- Party Planner Polls ----------
  function renderPolls(d) {
    $("#planner-month-label").textContent = `${d.month_name} ${d.year}`;
    const grid = $("#polls-grid");
    grid.innerHTML = (d.polls || [])
      .map((p) => {
        const optsHtml = p.options
          .map((o) => {
            const voted = p.user_vote === o.id;
            const votersText = o.voters.length ? o.voters.join(", ") : "";
            return `
              <button type="button" class="poll-option-btn ${voted ? "voted" : ""}" data-poll-id="${p.id}" data-opt-id="${o.id}">
                <div class="poll-bar-fill" style="width:${o.percent}%"></div>
                <div class="poll-opt-content">
                  <span>${voted ? "✅ " : ""}${esc(o.label)}</span>
                  <span>${o.votes} (${o.percent}%)</span>
                </div>
                ${votersText ? `<div class="poll-opt-voters">${esc(votersText)}</div>` : ""}
              </button>
            `;
          })
          .join("");
        return `
          <div class="poll-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <h4 class="poll-title">${esc(p.title)}</h4>
              <span class="muted-sm">${p.total_votes} vote${p.total_votes === 1 ? "" : "s"}</span>
            </div>
            <div class="poll-options">${optsHtml}</div>
            <form class="poll-add-opt" data-add-opt-poll="${p.id}">
              <input type="text" class="input-field" placeholder="+ Suggest an option..." required />
              <button type="submit" class="btn btn-xs btn-soft">Add</button>
            </form>
          </div>
        `;
      })
      .join("");

    grid.querySelectorAll("[data-poll-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api(`/api/polls/${btn.dataset.pollId}/vote`, {
            method: "POST",
            body: { option_id: Number(btn.dataset.optId) },
          });
          toast("Vote recorded! 🗳️", "success");
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    grid.querySelectorAll("[data-add-opt-poll]").forEach((form) => {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const input = form.querySelector("input");
        const label = input.value.trim();
        if (!label) return;
        try {
          await api(`/api/polls/${form.dataset.addOptPoll}/options`, {
            method: "POST",
            body: { label },
          });
          input.value = "";
          toast("Option added!", "success");
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  // ---------- Fund ----------
  function renderFund(d) {
    const f = d.fund;
    const sym = d.payment_config.currency_symbol || "₹";
    $("#fund-year-label").textContent = f.year;
    $("#fund-balance-val").textContent = formatMoney(f.balance, sym);
    $("#fund-added-val").textContent = formatMoney(f.total_added, sym);
    $("#fund-spent-val").textContent = formatMoney(f.total_expenses, sym);
    const isAdmin = state.session?.role === "admin";
    $("#fund-added-sub").textContent = f.carry_forward > 0
      ? `Includes ${formatMoney(f.carry_forward, sym)} carried forward from prior year`
      : "Auto-carries forward each year";
    $("#fund-pending-note").textContent = (isAdmin && f.pending_count > 0)
      ? `${f.pending_count} pending contribution (${formatMoney(f.pending_amount, sym)}) awaiting Admin approval`
      : "All users can view • Only Admins can edit balance";

    // Monthly spending breakdown
    const maxSpent = Math.max(1, ...f.monthly_expenses.map((m) => m.spent));
    $("#monthly-expenses-grid").innerHTML = f.monthly_expenses
      .map((m) => {
        const pct = Math.round((m.spent / maxSpent) * 100);
        return `
          <div class="month-exp-tile">
            <div class="month-exp-top">
              <span>${MONTHS_SHORT[m.month]}</span>
              <span>${formatMoney(m.spent, sym)}</span>
            </div>
            <div class="month-exp-bar"><div style="width:${m.spent > 0 ? Math.max(8, pct) : 0}%"></div></div>
          </div>
        `;
      })
      .join("");

    // Transactions ledger (Team sees expenses only; Admin sees full ledger)
    $("#ledger-section-title").textContent = isAdmin ? "📒 Full Fund Ledger (Admin View)" : "🍰 Monthly Celebration Expenses";
    $("#ledger-section-sub").textContent = isAdmin
      ? "All contributions, monthly expenses, and admin adjustments"
      : "Monthly spending on team birthday celebrations";

    const txs = d.transactions || [];
    const list = $("#transactions-list");
    if (txs.length === 0) {
      list.innerHTML = isAdmin
        ? `<p class="muted-sm" style="text-align:center; padding:14px;">No fund transactions yet for ${f.year}. Default balance is ${formatMoney(0, sym)}.</p>`
        : `<p class="muted-sm" style="text-align:center; padding:14px;">No celebration expenses recorded yet for ${f.year}.</p>`;
      return;
    }
    list.innerHTML = txs
      .map((t) => {
        const icon = t.tx_type === "expense" ? "🍰" : t.tx_type === "adjustment" ? "⚖️" : "💖";
        const sign = t.tx_type === "expense" ? "-" : t.amount >= 0 ? "+" : "";
        const amtClass = t.tx_type === "expense" || t.amount < 0 ? "text-rose" : "text-green";
        const monthTag = t.month ? `${MONTHS_SHORT[t.month]} ${t.year}` : `${t.year}`;
        const via = t.payment_method ? `via ${t.payment_method.toUpperCase()}` : "";
        const who = t.contributor_name ? `by ${t.contributor_name}` : "";
        const ref = t.payment_ref ? `• Ref: ${t.payment_ref}` : "";
        const delBtn = isAdmin
          ? `<button type="button" class="btn btn-xs btn-ghost" data-del-tx="${t.id}" title="Delete entry">🗑️</button>`
          : "";
        return `
          <div class="tx-row">
            <div class="tx-left">
              <div class="tx-icon ${t.tx_type}">${icon}</div>
              <div>
                <div class="tx-title">${esc(t.description)}</div>
                <div class="tx-sub">${esc([monthTag, who, via, ref].filter(Boolean).join(" "))}</div>
              </div>
            </div>
            <div class="tx-right">
              <span class="status-pill ${t.status}">${esc(t.status)}</span>
              <span class="tx-amount ${amtClass}">${sign}${formatMoney(Math.abs(t.amount), sym)}</span>
              ${delBtn}
            </div>
          </div>
        `;
      })
      .join("");

    list.querySelectorAll("[data-del-tx]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Delete this ledger entry? The fund balance will recalculate automatically.")) return;
        try {
          await api(`/api/admin/fund/transactions/${btn.dataset.delTx}`, { method: "DELETE" });
          toast("Transaction deleted", "success");
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  // ---------- Directory ----------
  function renderDirectory(d) {
    const query = ($("#directory-search").value || "").trim().toLowerCase();
    const members = (d.all_members || []).filter(
      (m) => !query || m.name.toLowerCase().includes(query) || (m.department || "").toLowerCase().includes(query)
    );
    const byMonth = {};
    for (let m = 1; m <= 12; m++) byMonth[m] = [];
    members.forEach((m) => byMonth[m.birth_month].push(m));

    $("#directory-grid").innerHTML = Object.entries(byMonth)
      .filter(([, arr]) => arr.length > 0 || !query)
      .map(([m, arr]) => `
        <div class="dir-month-card">
          <div class="dir-month-title">
            <span>${MONTHS[Number(m)]}</span>
            <span>${arr.length}</span>
          </div>
          ${arr.length === 0
            ? `<div class="muted-sm">No birthdays</div>`
            : arr
                .map(
                  (mem) => `
                  <div class="dir-member-item">
                    <div class="dir-avatar" style="background:${esc(mem.avatar_color)}">${esc(mem.avatar_emoji)}</div>
                    <div>
                      <div style="font-weight:700; font-size:0.9rem;">${esc(mem.name)}</div>
                      <div class="muted-sm" style="margin:0; font-size:0.76rem;">${esc(mem.department || "Team Member")}</div>
                    </div>
                  </div>
                `
                )
                .join("")}
        </div>
      `)
      .join("");
  }

  $("#directory-search").addEventListener("input", () => {
    if (state.dashboard) renderDirectory(state.dashboard);
  });

  // ---------- Modals & Contribute (UPI + Razorpay) ----------
  function openModal(id) {
    $(`#${id}`).classList.remove("hidden");
  }
  function closeModal(id) {
    $(`#${id}`).classList.add("hidden");
  }
  $$("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });
  $$(".modal-backdrop").forEach((bd) => {
    bd.addEventListener("click", (e) => {
      if (e.target === bd) bd.classList.add("hidden");
    });
  });

  function updateUPIQR() {
    if (!state.dashboard) return;
    const cfg = state.dashboard.payment_config;
    const amount = Number($("#pay-amount").value || 0);
    const note = ($("#pay-note").value || "Birthday Fund").trim();
    const params = new URLSearchParams({
      pa: cfg.upi_id,
      pn: cfg.upi_payee_name,
      cu: "INR",
      tn: note,
    });
    if (amount > 0) params.set("am", amount.toFixed(2));
    const upiUrl = `upi://pay?${params.toString()}`;
    $("#upi-id-display").textContent = cfg.upi_id;
    $("#upi-deep-link").href = upiUrl;
    try {
      $("#upi-qr-container").innerHTML = window.SimpleQR.toSVG(upiUrl);
    } catch {
      $("#upi-qr-container").innerHTML = `<span class="muted-sm">UPI QR unavailable</span>`;
    }
  }

  $("#open-contribute-btn").addEventListener("click", () => {
    if (!state.dashboard) return;
    $("#pay-name").value = state.session?.display_name || "";
    $("#upi-ref").value = "";
    $("#rzp-ref").value = "";
    const cfg = state.dashboard.payment_config;
    const rzpLink = (cfg.razorpay_payment_link || "").trim();
    const linkBtn = $("#rzp-payment-link-btn");
    const linkConfirm = $("#rzp-link-confirm-box");
    const checkoutBtn = $("#pay-razorpay-btn");

    if (rzpLink) {
      linkBtn.href = rzpLink;
      linkBtn.classList.remove("hidden");
      linkConfirm.classList.remove("hidden");
      checkoutBtn.classList.toggle("hidden", !cfg.razorpay_live);
      $("#rzp-mode-banner").innerHTML = `✅ <strong>Razorpay Payment Page Connected</strong> (<a href="${esc(rzpLink)}" target="_blank" rel="noopener noreferrer">${esc(rzpLink)}</a>). Complete your payment there, then click below so Admin can credit it to the fund!`;
    } else if (cfg.razorpay_live) {
      linkBtn.classList.add("hidden");
      linkConfirm.classList.add("hidden");
      checkoutBtn.classList.remove("hidden");
      $("#rzp-mode-banner").innerHTML = `✅ <strong>Razorpay Checkout Connected</strong> (Key: <code>${esc(cfg.razorpay_key_id)}</code>). Payments automatically update the fund balance.`;
    } else {
      linkBtn.classList.add("hidden");
      linkConfirm.classList.add("hidden");
      checkoutBtn.classList.remove("hidden");
      $("#rzp-mode-banner").innerHTML = `🧪 <strong>Razorpay Test / Demo Mode</strong>: Add a Razorpay Payment Link or API Keys in Admin Settings to accept real payments.`;
    }
    updateUPIQR();
    openModal("contribute-modal");
  });

  $$(".pay-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.payTab;
      $$(".pay-tab").forEach((b) => b.classList.toggle("active", b === btn));
      $("#pay-panel-upi").classList.toggle("hidden", target !== "upi");
      $("#pay-panel-razorpay").classList.toggle("hidden", target !== "razorpay");
    });
  });

  $$(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      $("#pay-amount").value = btn.dataset.amt;
      updateUPIQR();
    });
  });
  $("#pay-amount").addEventListener("input", updateUPIQR);
  $("#pay-note").addEventListener("input", updateUPIQR);

  $("#copy-upi-btn").addEventListener("click", async () => {
    const upiId = state.dashboard?.payment_config?.upi_id || "";
    try {
      await navigator.clipboard.writeText(upiId);
      toast(`Copied ${upiId}`, "success");
    } catch {
      toast(`UPI ID: ${upiId}`);
    }
  });

  $("#submit-upi-btn").addEventListener("click", async () => {
    const amount = Number($("#pay-amount").value || 0);
    if (amount <= 0) return toast("Please enter a valid amount", "error");
    try {
      await api("/api/fund/contribute/upi", {
        method: "POST",
        body: {
          amount,
          year: state.selectedYear,
          month: state.selectedMonth,
          contributor_name: $("#pay-name").value.trim(),
          anonymous: $("#pay-anon").checked,
          note: $("#pay-note").value.trim(),
          payment_ref: $("#upi-ref").value.trim(),
        },
      });
      closeModal("contribute-modal");
      toast("UPI contribution submitted! Waiting for Admin approval ⏳", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  $("#submit-rzp-link-btn").addEventListener("click", async () => {
    const amount = Number($("#pay-amount").value || 0);
    if (amount <= 0) return toast("Please enter a valid amount", "error");
    try {
      await api("/api/fund/contribute/razorpay/link", {
        method: "POST",
        body: {
          amount,
          year: state.selectedYear,
          month: state.selectedMonth,
          contributor_name: $("#pay-name").value.trim(),
          anonymous: $("#pay-anon").checked,
          note: $("#pay-note").value.trim(),
          payment_ref: $("#rzp-ref").value.trim(),
        },
      });
      closeModal("contribute-modal");
      toast("Razorpay contribution submitted! Waiting for Admin approval ⏳", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  async function loadRazorpayScript() {
    if (window.Razorpay) return true;
    return new Promise((resolve) => {
      const s = document.createElement("script");
      s.src = "https://checkout.razorpay.com/v1/checkout.js";
      s.onload = () => resolve(true);
      s.onerror = () => resolve(false);
      document.head.appendChild(s);
    });
  }

  $("#pay-razorpay-btn").addEventListener("click", async () => {
    const amount = Number($("#pay-amount").value || 0);
    if (amount <= 0) return toast("Please enter a valid amount", "error");
    const contributor_name = $("#pay-name").value.trim();
    const anonymous = $("#pay-anon").checked;
    const note = $("#pay-note").value.trim();

    try {
      const order = await api("/api/fund/contribute/razorpay/create-order", {
        method: "POST",
        body: { amount, contributor_name, anonymous, note, year: state.selectedYear, month: state.selectedMonth },
      });

      if (order.demo_mode) {
        if (!confirm(`Simulate Razorpay payment of ${formatMoney(amount)} in Test Mode?`)) return;
        await api("/api/fund/contribute/razorpay/verify", {
          method: "POST",
          body: {
            amount,
            year: state.selectedYear,
            month: state.selectedMonth,
            contributor_name,
            anonymous,
            note,
            demo_mode: true,
            razorpay_order_id: order.order_id,
            razorpay_payment_id: `pay_demo_${Date.now()}`,
          },
        });
        closeModal("contribute-modal");
        launchConfetti();
        toast("Test Razorpay payment credited to the Birthday Fund! 🎉", "success");
        loadDashboard();
        return;
      }

      const loaded = await loadRazorpayScript();
      if (!loaded) {
        toast("Could not load Razorpay Checkout script. Check internet connection.", "error");
        return;
      }
      const rzp = new window.Razorpay({
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: state.dashboard.team_name,
        description: note || "Birthday Fund Contribution",
        order_id: order.order_id,
        handler: async (response) => {
          try {
            await api("/api/fund/contribute/razorpay/verify", {
              method: "POST",
              body: {
                amount,
                year: state.selectedYear,
                month: state.selectedMonth,
                contributor_name,
                anonymous,
                note,
                demo_mode: false,
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              },
            });
            closeModal("contribute-modal");
            launchConfetti();
            toast("Payment successful! Fund balance updated 🎉", "success");
            loadDashboard();
          } catch (err) {
            toast(err.message, "error");
          }
        },
        theme: { color: "#ff5c77" },
      });
      rzp.open();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Add Joke Modal
  $("#open-add-joke-btn").addEventListener("click", () => {
    $("#new-joke-month-label").textContent = MONTHS[state.selectedMonth];
    $("#new-joke-text").value = "";
    openModal("joke-modal");
  });
  $("#add-joke-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("#new-joke-text").value.trim();
    if (!text) return;
    try {
      await api("/api/jokes", {
        method: "POST",
        body: { month: state.selectedMonth, text },
      });
      closeModal("joke-modal");
      toast("Joke added for " + MONTHS[state.selectedMonth] + "! 😂", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Quick Add Birthday Person Modal (Admin)
  function openQuickAddMember(month) {
    $("#qmem-month").value = month || state.selectedMonth;
    $("#qmem-names").value = "";
    $("#qmem-dept").value = "";
    $("#qmem-emoji").value = "🎂";
    openModal("add-member-modal");
    setTimeout(() => $("#qmem-names").focus(), 50);
  }
  $("#spotlight-add-member-btn").addEventListener("click", () => openQuickAddMember(state.selectedMonth));
  $("#directory-add-member-btn").addEventListener("click", () => openQuickAddMember(state.selectedMonth));

  const quickColors = ["#ff5c77", "#ff8a4c", "#6366f1", "#10b981", "#ec4899", "#f59e0b", "#8b5cf6"];
  $("#quick-add-member-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const birth_month = Number($("#qmem-month").value);
    const names = $("#qmem-names").value.split("\n").map((s) => s.trim()).filter(Boolean);
    const department = $("#qmem-dept").value.trim();
    const avatar_emoji = $("#qmem-emoji").value.trim() || "🎂";
    if (names.length === 0) return toast("Please enter at least one name", "error");
    try {
      for (let i = 0; i < names.length; i++) {
        await api("/api/admin/members", {
          method: "POST",
          body: {
            name: names[i],
            birth_month,
            department,
            avatar_emoji,
            avatar_color: quickColors[(i + birth_month) % quickColors.length],
          },
        });
      }
      closeModal("add-member-modal");
      toast(`Added ${names.length} ${names.length === 1 ? "person" : "people"} to ${MONTHS[birth_month]}! 🎉`, "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // New Poll Modal (Admin)
  $("#open-new-poll-btn").addEventListener("click", () => {
    $("#new-poll-title").value = "";
    $("#new-poll-options").value = "";
    openModal("poll-modal");
  });
  $("#new-poll-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = $("#new-poll-title").value.trim();
    const options = $("#new-poll-options").value.split("\n").map((s) => s.trim()).filter(Boolean);
    try {
      await api("/api/admin/polls", {
        method: "POST",
        body: { month: state.selectedMonth, year: state.selectedYear, title, options },
      });
      closeModal("poll-modal");
      toast("Party poll created! 🗳️", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // ---------- Admin Panel ----------
  function renderAdminPanel(d) {
    const sym = d.payment_config.currency_symbol || "₹";
    const pending = (d.transactions || []).filter((t) => t.status === "pending");

    // Update badges
    $("#admin-pending-count").textContent = `${pending.length} pending`;
    $("#nav-pending-badge").textContent = pending.length;
    $("#nav-pending-badge").classList.toggle("hidden", pending.length === 0);
    $("#mobile-pending-badge").classList.toggle("hidden", pending.length === 0);

    const pendingList = $("#admin-pending-list");
    if (pending.length === 0) {
      pendingList.innerHTML = `<p class="muted-sm">No pending UPI contributions right now. All caught up! ✅</p>`;
    } else {
      pendingList.innerHTML = pending
        .map(
          (t) => `
          <div class="tx-row">
            <div class="tx-left">
              <div class="tx-icon credit">📱</div>
              <div>
                <div class="tx-title">${esc(t.contributor_name || "Team Member")} — ${formatMoney(t.amount, sym)}</div>
                <div class="tx-sub">${esc(t.description)} ${t.payment_ref ? `• UTR: ${esc(t.payment_ref)}` : ""} • ${esc(t.created_at.replace("T", " "))}</div>
              </div>
            </div>
            <div class="tx-right">
              <button type="button" class="btn btn-xs btn-success" data-review-tx="${t.id}" data-action="approve">✅ Approve</button>
              <button type="button" class="btn btn-xs btn-danger" data-review-tx="${t.id}" data-action="reject">✖ Reject</button>
            </div>
          </div>
        `
        )
        .join("");

      pendingList.querySelectorAll("[data-review-tx]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await api(`/api/admin/fund/transactions/${btn.dataset.reviewTx}/review`, {
              method: "POST",
              body: { action: btn.dataset.action },
            });
            toast(
              btn.dataset.action === "approve" ? "Contribution approved & balance updated! 💰" : "Contribution rejected",
              "success"
            );
            loadDashboard();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    }

    // Recent Payments Overview (Last 20 — Admin Only)
    const recentPays = d.recent_payments || [];
    $("#admin-recent-pay-count").textContent = `${recentPays.length} recent`;
    const recentPayList = $("#admin-recent-payments-list");
    if (recentPays.length === 0) {
      recentPayList.innerHTML = `<p class="muted-sm">No contributor payments recorded yet.</p>`;
    } else {
      recentPayList.innerHTML = recentPays
        .map(
          (t) => `
          <div class="tx-row">
            <div class="tx-left">
              <div class="tx-icon credit">💖</div>
              <div>
                <div class="tx-title">${esc(t.contributor_name || "Team Member")}</div>
                <div class="tx-sub">${esc(t.description)} • ${esc((t.payment_method || "manual").toUpperCase())}${t.payment_ref ? ` • Ref: ${esc(t.payment_ref)}` : ""} • ${esc(t.created_at.replace("T", " ").slice(0, 16))}</div>
              </div>
            </div>
            <div class="tx-right">
              <span class="tx-amount text-green">+${formatMoney(t.amount, sym)}</span>
            </div>
          </div>
        `
        )
        .join("");
    }

    // Team members management list
    const mList = $("#admin-members-table");
    mList.innerHTML = (d.all_members || [])
      .map(
        (m) => `
        <div class="tx-row">
          <div class="tx-left">
            <div class="dir-avatar" style="background:${esc(m.avatar_color)}">${esc(m.avatar_emoji)}</div>
            <div>
              <div class="tx-title">${esc(m.name)}</div>
              <div class="tx-sub">${MONTHS[m.birth_month]}${m.department ? ` • ${esc(m.department)}` : ""}</div>
            </div>
          </div>
          <div class="tx-right">
            <button type="button" class="btn btn-xs btn-soft" data-edit-mem="${m.id}">Edit</button>
            <button type="button" class="btn btn-xs btn-danger" data-del-mem="${m.id}">Delete</button>
          </div>
        </div>
      `
      )
      .join("");

    mList.querySelectorAll("[data-edit-mem]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mem = d.all_members.find((x) => x.id === Number(btn.dataset.editMem));
        if (!mem) return;
        $("#mem-id").value = mem.id;
        $("#mem-name").value = mem.name;
        $("#mem-month").value = mem.birth_month;
        $("#mem-dept").value = mem.department || "";
        $("#mem-emoji").value = mem.avatar_emoji || "🎂";
        $("#mem-color").value = mem.avatar_color || "#ff5c77";
        $("#mem-submit-btn").textContent = "Save Changes";
        $("#mem-cancel-btn").classList.remove("hidden");
        $("#mem-name").focus();
      });
    });

    mList.querySelectorAll("[data-del-mem]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Remove this team member?")) return;
        try {
          await api(`/api/admin/members/${btn.dataset.delMem}`, { method: "DELETE" });
          toast("Member removed", "success");
          loadDashboard();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  // Admin: Direct Edit Current Balance / Total Added / Total Spent
  const fundFieldLabels = {
    balance: { title: "✏️ Edit Current Fund Balance", label: "New Current Fund Balance" },
    total_added: { title: "✏️ Edit Total Added / Contributed", label: "New Total Added Amount" },
    total_expenses: { title: "✏️ Edit Total Spent This Year", label: "New Total Spent Amount" },
  };
  $$("[data-edit-fund]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!state.dashboard || state.session?.role !== "admin") return;
      const field = btn.dataset.editFund;
      const meta = fundFieldLabels[field];
      $("#edit-fund-field").value = field;
      $("#edit-fund-title").textContent = `${meta.title} (${state.selectedYear})`;
      $("#edit-fund-label").textContent = meta.label;
      $("#edit-fund-value").value = state.dashboard.fund[field] ?? 0;
      $("#edit-fund-note").value = "";
      openModal("edit-fund-modal");
      setTimeout(() => $("#edit-fund-value").focus(), 50);
    });
  });

  $("#edit-fund-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/admin/fund/edit-summary", {
        method: "POST",
        body: {
          field: $("#edit-fund-field").value,
          value: Number($("#edit-fund-value").value),
          year: state.selectedYear,
          month: state.selectedMonth,
          description: $("#edit-fund-note").value.trim(),
        },
      });
      closeModal("edit-fund-modal");
      toast("Fund totals updated! 💰", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Admin: Record Monthly Expense
  $("#admin-expense-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/admin/fund/expense", {
        method: "POST",
        body: {
          month: Number($("#exp-month").value),
          year: state.selectedYear,
          amount: Number($("#exp-amount").value),
          description: $("#exp-desc").value.trim(),
        },
      });
      $("#exp-amount").value = "";
      $("#exp-desc").value = "";
      toast("Monthly expense recorded & balance updated! 🍰", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Admin: Update Fund Balance
  $("#admin-balance-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/admin/fund/balance", {
        method: "POST",
        body: {
          mode: $("#bal-mode").value,
          amount: Number($("#bal-amount").value),
          year: state.selectedYear,
          month: state.selectedMonth,
          description: $("#bal-desc").value.trim(),
        },
      });
      $("#bal-amount").value = "";
      $("#bal-desc").value = "";
      toast("Fund balance updated! 💰", "success");
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Admin: Add / Edit Member
  function resetMemberForm() {
    $("#mem-id").value = "";
    $("#mem-name").value = "";
    $("#mem-dept").value = "";
    $("#mem-emoji").value = "🎂";
    $("#mem-color").value = "#ff5c77";
    $("#mem-submit-btn").textContent = "Add Member";
    $("#mem-cancel-btn").classList.add("hidden");
  }
  $("#mem-cancel-btn").addEventListener("click", resetMemberForm);

  $("#admin-member-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = $("#mem-id").value;
    const payload = {
      name: $("#mem-name").value.trim(),
      birth_month: Number($("#mem-month").value),
      department: $("#mem-dept").value.trim(),
      avatar_emoji: $("#mem-emoji").value.trim() || "🎂",
      avatar_color: $("#mem-color").value || "#ff5c77",
    };
    try {
      if (id) {
        await api(`/api/admin/members/${id}`, { method: "PUT", body: payload });
        toast("Member updated! 🎂", "success");
      } else {
        await api("/api/admin/members", { method: "POST", body: payload });
        toast("Team member added! 🎉", "success");
      }
      resetMemberForm();
      loadDashboard();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Admin: Settings
  async function loadAdminSettings() {
    try {
      const s = await api("/api/admin/settings");
      $("#set-team-name").value = s.team_name || "";
      $("#set-currency").value = s.currency_symbol || "₹";
      $("#set-upi-id").value = s.upi_id || "";
      $("#set-upi-name").value = s.upi_payee_name || "";
      $("#set-rzp-link").value = s.razorpay_payment_link || "";
      $("#set-rzp-key").value = s.razorpay_key_id || "";
      $("#set-rzp-secret").value = "";
      $("#set-team-pass").value = "";
      $("#set-admin-pin").value = "";
    } catch (err) {
      toast(err.message, "error");
    }
  }

  $("#admin-settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/admin/settings", {
        method: "PUT",
        body: {
          team_name: $("#set-team-name").value.trim(),
          currency_symbol: $("#set-currency").value.trim() || "₹",
          upi_id: $("#set-upi-id").value.trim(),
          upi_payee_name: $("#set-upi-name").value.trim(),
          razorpay_payment_link: $("#set-rzp-link").value.trim(),
          razorpay_key_id: $("#set-rzp-key").value.trim(),
          razorpay_key_secret: $("#set-rzp-secret").value.trim(),
          new_team_passcode: $("#set-team-pass").value.trim(),
          new_admin_pin: $("#set-admin-pin").value.trim(),
        },
      });
      toast("Settings saved! ⚙️", "success");
      loadDashboard();
      loadAdminSettings();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // ---------- Bootstrap ----------
  async function boot() {
    initInteractiveBackground();
    initSelectors();
    try {
      const me = await api("/api/auth/me");
      if (me.team_name) $("#auth-team-name").textContent = me.team_name;
      if (me.authenticated) {
        state.session = { role: me.role, display_name: me.display_name };
        showApp();
        await loadDashboard();
      } else {
        showAuth("member");
      }
    } catch {
      showAuth("member");
    }
  }

  boot();
})();
