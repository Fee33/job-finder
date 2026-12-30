// Charts for the Market insights page. Colors come from CSS custom properties,
// so light and dark mode each use their own validated steps.
(function () {
  const data = JSON.parse(document.getElementById("chart-data").textContent);
  const css = getComputedStyle(document.documentElement);
  const v = (name) => css.getPropertyValue(name).trim();
  const ink = v("--text-secondary"), grid = v("--grid"), s1 = v("--series-1"), s2 = v("--series-2");
  const labels = { it_support: "IT support", qa_testing: "QA / testing" };
  const pretty = (s) => labels[s] || (s.charAt(0).toUpperCase() + s.slice(1)).replace(/_/g, " ");

  Chart.defaults.font.family = 'system-ui, -apple-system, "Segoe UI", sans-serif';
  Chart.defaults.color = ink;
  Chart.defaults.plugins.tooltip.padding = 10;

  // Writes each bar's value just past its end, so the numbers read without hovering.
  const endLabels = (format) => ({
    id: "endLabels",
    afterDatasetsDraw(chart) {
      const ctx = chart.ctx;
      ctx.save();
      ctx.fillStyle = v("--text-primary");
      ctx.font = "12px " + Chart.defaults.font.family;
      ctx.textBaseline = "middle";
      chart.data.datasets.forEach((ds, i) => {
        chart.getDatasetMeta(i).data.forEach((bar, j) => {
          if (ds.data[j] == null) return;
          ctx.fillText(format(ds.data[j]), bar.x + 6, bar.y);
        });
      });
      ctx.restore();
    },
  });

  const hBarOptions = (suffix) => ({
    indexAxis: "y",
    maintainAspectRatio: false,
    layout: { padding: { right: 48 } },
    scales: {
      x: { beginAtZero: true, grid: { color: grid }, border: { display: false },
           ticks: { callback: (val) => val + suffix } },
      y: { grid: { display: false }, border: { color: v("--axis") }, ticks: { autoSkip: false } },
    },
    plugins: { legend: { display: false } },
  });
  const barStyle = { borderRadius: 4, borderSkipped: "start", maxBarThickness: 18, categoryPercentage: 0.8 };

  // Skills: one bar per skill, blue if it's on my resume, orange if not. The ✓ in the
  // label repeats that, so color isn't the only cue.
  const skills = data.skills.rows;
  new Chart(document.getElementById("skillsChart"), {
    type: "bar",
    data: {
      labels: skills.map((r) => r.label + (r.have ? " ✓" : "")),
      datasets: [{ data: skills.map((r) => r.pct), backgroundColor: skills.map((r) => (r.have ? s1 : s2)), ...barStyle }],
    },
    options: { ...hBarOptions("%"), plugins: { legend: { display: false },
      tooltip: { callbacks: { label: (c) => `${skills[c.dataIndex].pct}% of postings (${skills[c.dataIndex].count})` } } } },
    plugins: [endLabels((x) => x + "%")],
  });

  // Exclusion reasons: a single series, largest first.
  const ex = data.exclusions;
  new Chart(document.getElementById("exclusionsChart"), {
    type: "bar",
    data: { labels: ex.map((r) => r.label), datasets: [{ data: ex.map((r) => r.count), backgroundColor: s1, ...barStyle }] },
    options: hBarOptions(""),
    plugins: [endLabels((x) => x.toLocaleString())],
  });

  // Roles by area: two series side by side, one row per role.
  const roles = data.roles;
  new Chart(document.getElementById("rolesChart"), {
    type: "bar",
    data: {
      labels: roles.map((r) => pretty(r.role)),
      datasets: [
        { label: "Richmond area", data: roles.map((r) => r["Richmond area"]), backgroundColor: s1, ...barStyle, maxBarThickness: 12 },
        { label: "DC area", data: roles.map((r) => r["DC area"]), backgroundColor: s2, ...barStyle, maxBarThickness: 12 },
      ],
    },
    options: { ...hBarOptions(""), datasets: { bar: { borderColor: v("--surface-1"), borderWidth: { top: 1, bottom: 1 } } } },
    plugins: [endLabels((x) => x.toLocaleString())],
  });

  // Postings per day: one line, with a crosshair tooltip.
  const daily = data.daily;
  new Chart(document.getElementById("dailyChart"), {
    type: "line",
    data: {
      labels: daily.map((r) => new Date(r.day + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" })),
      datasets: [{ label: "Postings", data: daily.map((r) => r.count), borderColor: s1, backgroundColor: s1,
                   borderWidth: 2, pointRadius: 0, pointHoverRadius: 5, tension: 0 }],
    },
    options: {
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: {
        y: { beginAtZero: true, grid: { color: grid }, border: { display: false } },
        x: { grid: { display: false }, border: { color: v("--axis") }, ticks: { maxTicksLimit: 8 } },
      },
      plugins: { legend: { display: false } },
    },
  });
})();
