/* Chart.js helpers — theme-aware, redrawn on theme switch. */
(function () {
  if (typeof Chart === "undefined") return;

  // Brand palette — vibrant but cohesive
  const PALETTE = [
    "#10b981", "#f59e0b", "#3b82f6", "#ec4899", "#8b5cf6",
    "#14b8a6", "#ef4444", "#6366f1", "#84cc16", "#06b6d4",
    "#f97316", "#a855f7"
  ];

  function cssVar(name) {
    return getComputedStyle(document.documentElement)
      .getPropertyValue(name).trim();
  }

  function fmtMoney(v) {
    return "$" + Number(v).toLocaleString("en-US", {
      minimumFractionDigits: 0, maximumFractionDigits: 0
    });
  }

  // Common chart options derived from current theme
  function commonOpts() {
    const text = cssVar("--text-soft") || "#666";
    const grid = cssVar("--border-soft") || "rgba(0,0,0,0.06)";
    return {
      text, grid,
      font: { family: "'Plus Jakarta Sans', sans-serif", size: 12 },
    };
  }

  const charts = {};

  function build(canvas, type, data, customOpts = {}) {
    const c = commonOpts();
    const base = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: c.text, font: c.font, boxWidth: 10, boxHeight: 10, padding: 14 },
        },
        tooltip: {
          backgroundColor: cssVar("--bg-elev"),
          titleColor: cssVar("--text"),
          bodyColor: cssVar("--text-soft"),
          borderColor: cssVar("--border"),
          borderWidth: 1,
          padding: 12,
          titleFont: { ...c.font, weight: "600" },
          bodyFont: c.font,
          callbacks: {
            label: ctx => {
              const v = ctx.parsed.y ?? ctx.parsed;
              return ` ${ctx.dataset.label || ctx.label}: ${fmtMoney(v)}`;
            },
          },
        },
      },
      scales: type === "bar" || type === "line" ? {
        x: { ticks: { color: c.text, font: c.font }, grid: { display: false } },
        y: {
          ticks: { color: c.text, font: c.font, callback: v => fmtMoney(v) },
          grid: { color: c.grid, drawBorder: false },
          beginAtZero: true,
        },
      } : {},
    };
    const opts = Object.assign({}, base, customOpts);
    return new Chart(canvas, { type, data, options: opts });
  }

  // ---------- Pie: category expense breakdown ----------------------------
  function renderExpensePie(canvasId, items) {
    const el = document.getElementById(canvasId);
    if (!el || !items?.length) return;
    if (charts[canvasId]) charts[canvasId].destroy();
    const labels = items.map(i => `${i.icon} ${i.name}`);
    const totals = items.map(i => i.total);
    charts[canvasId] = build(el, "doughnut", {
      labels,
      datasets: [{
        data: totals,
        backgroundColor: PALETTE.slice(0, labels.length),
        borderColor: cssVar("--bg-elev"),
        borderWidth: 3,
        hoverOffset: 6,
      }],
    }, {
      cutout: "65%",
    });
  }

  // ---------- Bar: 6-month income vs expense ----------------------------
  function renderMonthlyBar(canvasId, trend) {
    const el = document.getElementById(canvasId);
    if (!el) return;
    if (charts[canvasId]) charts[canvasId].destroy();
    charts[canvasId] = build(el, "bar", {
      labels: trend.map(t => t.label),
      datasets: [
        {
          label: "Income",
          data: trend.map(t => t.income),
          backgroundColor: cssVar("--accent") || "#10b981",
          borderRadius: 6,
          maxBarThickness: 28,
        },
        {
          label: "Expense",
          data: trend.map(t => t.expense),
          backgroundColor: cssVar("--negative") || "#ef4444",
          borderRadius: 6,
          maxBarThickness: 28,
        },
      ],
    });
  }

  // ---------- Line: daily cash flow for current month -------------------
  function renderDailyLine(canvasId, daily) {
    const el = document.getElementById(canvasId);
    if (!el || !daily?.length) return;
    if (charts[canvasId]) charts[canvasId].destroy();
    charts[canvasId] = build(el, "line", {
      labels: daily.map(d => d.day),
      datasets: [
        {
          label: "Income",
          data: daily.map(d => d.income),
          borderColor: cssVar("--accent") || "#10b981",
          backgroundColor: "rgba(16,185,129,0.12)",
          tension: 0.4, fill: true, pointRadius: 0, borderWidth: 2,
        },
        {
          label: "Expense",
          data: daily.map(d => d.expense),
          borderColor: cssVar("--negative") || "#ef4444",
          backgroundColor: "rgba(239,68,68,0.10)",
          tension: 0.4, fill: true, pointRadius: 0, borderWidth: 2,
        },
      ],
    });
  }

  // ---------- Dashboard bootstrap ---------------------------------------
  let lastData = null;
  async function loadDashboardCharts() {
    try {
      const res = await fetch("/api/dashboard/charts");
      if (!res.ok) return;
      const data = await res.json();
      lastData = data;
      renderExpensePie("chart-expense-pie", data.expense_breakdown);
      renderMonthlyBar("chart-monthly-bar", data.monthly_trend);
      renderDailyLine ("chart-daily-line",  data.daily_series);
    } catch (e) {
      console.error("Failed to load charts", e);
    }
  }

  // Re-render on theme change so colours match
  document.addEventListener("themechange", () => {
    if (!lastData) return;
    setTimeout(() => {
      renderExpensePie("chart-expense-pie", lastData.expense_breakdown);
      renderMonthlyBar("chart-monthly-bar", lastData.monthly_trend);
      renderDailyLine ("chart-daily-line",  lastData.daily_series);
    }, 60);
  });

  // Expose for reports page (it provides its own data)
  window.ExpenseCharts = {
    renderExpensePie, renderMonthlyBar, renderDailyLine,
  };

  // Auto-run when the dashboard canvases are present
  if (document.getElementById("chart-expense-pie") ||
      document.getElementById("chart-monthly-bar")) {
    loadDashboardCharts();
  }
})();
