const state = { data: null, university: "all", salaryField: "", fieldSort: "desc" };
const money = value => new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(value);
const avg = values => values.filter(Number.isFinite).reduce((a, b) => a + b, 0) / values.filter(Number.isFinite).length;

function lineChart(container, labels, values, formatValue) {
  const width = 700, height = 220, pad = { l: 38, r: 12, t: 18, b: 30 };
  const valid = values.filter(Number.isFinite), min = Math.min(...valid), max = Math.max(...valid);
  const x = i => pad.l + i * (width - pad.l - pad.r) / (labels.length - 1);
  const y = value => pad.t + (max === min ? .5 : (max - value) / (max - min)) * (height - pad.t - pad.b);
  const points = values.map((value, i) => `${x(i)},${y(value)}`).join(" ");
  const grid = [0, .5, 1].map(r => `<line class="gridline" x1="${pad.l}" x2="${width - pad.r}" y1="${pad.t + r * (height - pad.t - pad.b)}" y2="${pad.t + r * (height - pad.t - pad.b)}"/>`).join("");
  const labelsSvg = labels.map((label, i) => `<text class="chart-label" x="${x(i)}" y="${height - 5}" text-anchor="middle">${label}</text>`).join("");
  const dots = values.map((value, i) => Number.isFinite(value) ? `<circle class="line-dot" cx="${x(i)}" cy="${y(value)}" r="5"/><text class="chart-value" x="${x(i)}" y="${y(value) - 13}" text-anchor="middle">${formatValue(value)}</text>` : "").join("");
  container.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img">${grid}<polyline class="line-path" points="${points}"/>${dots}${labelsSvg}</svg>`;
}

function updateNotes() {
  const rows = state.data.notes.filter(row => state.university === "all" || row.university === state.university);
  const values = ["2022", "2023", "2024", "2025", "2026"].map(year => avg(rows.map(row => row.years[year]).filter(Number.isFinite)));
  lineChart(document.querySelector("#notes-chart"), ["2022", "2023", "2024", "2025", "2026"], values, value => value.toFixed(1));
  const byCampus = Object.entries(rows.reduce((acc, row) => {
    acc[row.campus] = acc[row.campus] || [];
    acc[row.campus].push(row.average);
    return acc;
  }, {})).map(([campus, values]) => [campus, avg(values.filter(Number.isFinite))]).filter(([, value]) => Number.isFinite(value)).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const max = byCampus[0]?.[1] || 1;
  document.querySelector("#campus-ranking").innerHTML = byCampus.map(([campus, value], i) => `<div class="ranking-row"><span class="rank">0${i + 1}</span><span class="rank-name">${campus}</span><span class="rank-bar"><i style="width:${value / max * 100}%"></i></span><span class="rank-value">${value.toFixed(2)}</span></div>`).join("");
}

function updateSalary() {
  const rows = state.data.salaries.filter(row => row.level === "ambito_amplio" && row.field === state.salaryField);
  lineChart(document.querySelector("#salary-chart"), rows.map(row => row.year), rows.map(row => row.value), value => `${Math.round(value / 1000)}k`);
}

function updateFields() {
  const allRows = state.data.salaries.filter(row => row.level === "campo_detallado");
  const rows = [...allRows].sort((a, b) => state.fieldSort === "asc" ? a.value - b.value : b.value - a.value).slice(0, 10);
  const max = Math.max(...allRows.map(row => row.value), 1);
  document.querySelector("#fields-chart").innerHTML = rows.map(row => `<div class="field-row"><span class="field-name" title="${row.field}">${row.field}</span><span class="field-track"><i style="width:${row.value / max * 100}%"></i></span><span class="field-value">${money(row.value)}</span></div>`).join("");
}

function updateExploration() {
  const correlation = state.data.correlation;
  document.querySelector("#correlation-results").innerHTML = correlation.map(row => `<div class="correlation-row"><span>${row.unit}</span><strong>${row.spearman.toFixed(2)}</strong><small>rho de Spearman · ${row.observations} campos · r de Pearson ${row.pearson.toFixed(2)}</small></div>`).join("");
  const byYear = Object.entries(state.data.coverage.reduce((acc, row) => {
    acc[row.year] = acc[row.year] || { expected: 0, available: 0 };
    acc[row.year].expected += row.expected;
    acc[row.year].available += row.available;
    return acc;
  }, {}));
  const averageCoverage = avg(byYear.map(([, row]) => row.available / row.expected * 100));
  document.querySelector("#coverage-summary").innerHTML = `<strong>${averageCoverage.toFixed(1)}%</strong><span>cobertura media 2022–2026</span>`;
  document.querySelector("#coverage-bars").innerHTML = byYear.map(([year, row]) => `<div class="coverage-row"><span>${year}</span><i><b style="width:${row.available / row.expected * 100}%"></b></i><small>${(row.available / row.expected * 100).toFixed(0)}%</small></div>`).join("");
  const degrees = state.data.notes.filter(row => row.mapping).sort((a, b) => a.degree.localeCompare(b.degree, "es"));
  const byDegree = Object.groupBy ? Object.groupBy(degrees, row => row.degree) : degrees.reduce((groups, row) => {
    (groups[row.degree] ||= []).push(row);
    return groups;
  }, {});
  const selector = document.querySelector("#degree-filter");
  const degreeNames = Object.keys(byDegree).sort((a, b) => a.localeCompare(b, "es"));
  const renderDegree = degree => {
    const matches = byDegree[degree];
    if (!matches?.length) return;
    const row = matches[0];
    const metric = value => value == null ? "—" : value.toFixed(1) + "%";
    const campuses = matches.map(item => `${item.university} · ${item.campus}`).join(" / ");
    const averages = matches.map(item => item.average).filter(Number.isFinite);
    const hasUnverified = matches.some(item => item.averageType === "reference_unverified");
    const noteLabel = hasUnverified ? "Nota media (incluye referencia)" : "Nota media verificada";
    const noteStatus = hasUnverified ? "Parte de la media procede de cifras no verificadas" : `${matches.length} campus · media de fichas verificadas`;
    document.querySelector("#degree-detail").innerHTML = `<div><span class="detail-label">Rama SIIU</span><strong>${row.branch || "—"}</strong><small>Área general de conocimiento del grado.</small></div><div><span class="detail-label">${noteLabel}</span><strong>${averages.length ? avg(averages).toFixed(2) : "—"}</strong><small>${noteStatus}</small></div><div><span class="detail-label">Cotización 2024 del campo</span><strong>${row.fieldSalary ? money(row.fieldSalary) : "—"}</strong><small>Base media anual en España, 4 años tras egresar.</small></div>`;
    const careers = document.querySelector("#degree-careers");
    careers.innerHTML = `<span class="sim-kicker">Salidas profesionales del campo</span>${careersHtml(row.mapping)}`;
    animateBars(careers);
  };
  const byBranch = degreeNames.reduce((groups, degree) => {
    const branch = byDegree[degree][0].branch || "Sin rama";
    (groups[branch] ||= []).push(degree);
    return groups;
  }, {});
  selector.innerHTML = Object.keys(byBranch).sort((a, b) => a.localeCompare(b, "es")).map(branch => `<optgroup label="${branch}">${byBranch[branch].map(degree => `<option value="${degree}">${degree}</option>`).join("")}</optgroup>`).join("");
  const showDegree = degree => {
    const field = byDegree[degree][0].mapping;
    document.querySelector("#degree-campuses").textContent = [...new Set(byDegree[degree].map(row => `${row.university} · ${row.campus}`))].join("  /  ") + (field ? `   —   Campo U-Ranking: ${field}` : "");
    renderDegree(degree);
  };
  selector.addEventListener("change", event => showDegree(event.target.value));
  if (degreeNames.length) { selector.value = degreeNames[0]; showDegree(degreeNames[0]); }
  document.querySelector("#sources").innerHTML = state.data.sources.map(source => `<a class="source-card" href="${source.url}" target="_blank" rel="noreferrer"><span class="source-icon">↗</span><strong>${source.name}</strong><span>${source.detail}</span></a>`).join("");
}

function coefficients(code) {
  return Object.fromEntries(state.data.model.coefficients.filter(row => row.model === code).map(row => [row.term, row.value]));
}

function predict(branch, note) {
  const c = coefficients("M3");
  if (!branch || !Number.isFinite(note)) return null;
  return c.intercepto + c.nota * note + (c[`rama: ${branch}`] || 0);
}

function updateModel() {
  const model = state.data.model;
  document.querySelector("#model-n").textContent = model.fields.length;
  setupSimulator(model);
  renderResiduals();
}

const YEARS = ["2022", "2023", "2024", "2025", "2026"];
const pct = value => value == null ? "—" : `${value.toFixed(0)} %`;

function normCdf(z) {
  const t = 1 / (1 + 0.3275911 * Math.abs(z) / Math.SQRT2);
  const erf = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-z * z / 2);
  return z >= 0 ? (1 + erf) / 2 : (1 - erf) / 2;
}

function animateBars(container) {
  requestAnimationFrame(() => requestAnimationFrame(() => container.querySelectorAll("[data-w]").forEach(bar => { bar.style.width = bar.dataset.w; })));
}

const SALARY_ORDER = [["Menos de 700 euros"], ["De 700 a 999 euros"], ["De 1.000 a 1.499 euros"], ["De 1.500 a 1.999 euros"], ["De 2.000 a 2.499 euros"], ["De 2.500 a 2.999 euros"], ["De 3.000 euros en adelante"]];
const SALARY_SHORT = ["< 700 €", "700–999 €", "1.000–1.499 €", "1.500–1.999 €", "2.000–2.499 €", "2.500–2.999 €", "≥ 3.000 €"];
const LEVEL_SHORT = { "Título universitario (excepto doctorado o máster)": "Grado universitario", "Formación profesional de grado superior": "FP grado superior", "Formación profesional de grado medio / bachillerato": "FP medio / bachillerato", "Formación profesional básica": "FP básica", "ESO, EGB, etc ...": "ESO o inferior" };

function distribution(rows, { limit = 6, order = null, labels = null, color = "var(--teal)" } = {}) {
  if (!rows?.length) return `<div class="career-empty">Sin datos.</div>`;
  let list = order ? order.map((cats, i) => ({ category: cats.join(" + "), pct: rows.filter(r => cats.includes(r.category)).reduce((sum, r) => sum + r.pct, 0), label: labels[i] })) : [...rows].sort((a, b) => b.pct - a.pct).slice(0, limit).map(r => ({ ...r, label: LEVEL_SHORT[r.category] || r.category }));
  const max = Math.max(...list.map(r => r.pct), 1);
  return list.map(r => `<div class="dist-row" style="--bar:${color}"><span title="${r.category || r.label}">${r.label}</span><em><i data-w="${r.pct / max * 100}%"></i></em><b>${r.pct.toFixed(1)} %</b></div>`).join("");
}

function careersHtml(field) {
  const career = field && state.data.careers[field];
  if (!career) return `<div class="career-empty">No hay datos de salidas profesionales para este grado${field ? ` (campo «${field}»)` : " (sin campo asignado)"}.</div>`;
  const d = career.distributions;
  const kpis = [[pct(career.employment), "tasa de empleo"], [pct(career.unemployment), "tasa de paro"], [pct(career.highSalary), "cobra ≥ 2.000 € netos/mes"], [pct(career.universityLevel), "su puesto pide título universitario"], [pct(career.fastFirstJob), "primer empleo en < 6 meses"]];
  return `<div class="career-kpis">${kpis.map(([v, l]) => `<div class="career-kpi"><strong>${v}</strong><span>${l}</span></div>`).join("")}</div>
  <div class="career-grid">
    <div class="career-block"><h4>¿En qué trabajan?</h4>${distribution(d.ocupacion, { limit: 4, color: "#1b998b" })}</div>
    <div class="career-block"><h4>¿En qué sectores?</h4>${distribution(d.sector, { limit: 4, color: "#2f8fd8" })}</div>
    <div class="career-block"><h4>¿Cuánto cobran? (neto al mes)</h4>${distribution(d.sueldo, { order: SALARY_ORDER, labels: SALARY_SHORT, color: "#8e6bbf" })}</div>
    <div class="career-block"><h4>¿Qué formación pide su puesto?</h4>${distribution(d.nivel_formacion, { limit: 4, color: "#d99a2b" })}</div>
  </div>
  ${aiStrip(field)}
  <div class="career-source">Fuente: INE, Encuesta de Inserción Laboral de Titulados Universitarios 2019 (graduados 2013-14, España). Titulación EILU: «${career.eiluTitle}»${career.equivalence === "AGRUPADA_EN_EILU" ? " (el INE la publica agrupada con otros estudios)" : ""}. Datos nacionales, no exclusivos de UPV/UV.</div>`;
}

function aiStrip(field) {
  const ai = state.data.aiExposure.fields[field];
  if (!ai) return "";
  const level = ai.rank <= ai.total / 3 ? "alta" : ai.rank <= 2 * ai.total / 3 ? "media" : "baja";
  return `<a class="ai-strip" href="#ia"><span>Exposición a la IA</span><strong>${ai.index.toFixed(2)}</strong><em><i data-w="${(ai.index - 0.3) / 0.2 * 100}%"></i></em><small>Exposición ${level} · puesto ${ai.rank} de ${ai.total} campos · ver apartado 08 ↓</small></a>`;
}

function renderAI() {
  const ai = state.data.aiExposure;
  const groups = [...ai.groups].sort((a, b) => b.mean - a.mean);
  const gEl = document.querySelector("#ai-groups");
  gEl.innerHTML = groups.map(g => `<div class="ai-row${g.mean < 0.3 ? " low" : ""}"><span title="${g.group}">${g.group}<small>${g.occupations} ocupaciones · ${g.exposedShare.toFixed(0)} % expuestas</small></span><em><i data-w="${g.mean / 0.6 * 100}%"></i></em><b>${g.mean.toFixed(2)}</b></div>`).join("");
  document.querySelector("#ai-top").innerHTML = ai.topOccupations.slice(0, 8).map((o, i) => `<div class="ai-top"><i>${i + 1}</i><span>${o.name}<small>${o.group}</small></span><b>${o.score.toFixed(2)}</b></div>`).join("");
  const prof = ai.groups.find(g => g.group.startsWith("Profesionales"));
  if (prof) document.querySelector("#ai-range").textContent = `${prof.min.toFixed(2)} a ${prof.max.toFixed(2)}`;
  const entries = Object.entries(ai.fields);
  const fEl = document.querySelector("#ai-fields"), order = document.querySelector("#ai-order");
  const min = Math.min(...entries.map(([, f]) => f.index)), max = Math.max(...entries.map(([, f]) => f.index));
  const renderFields = () => {
    const sorted = entries.sort((a, b) => order.value === "desc" ? b[1].index - a[1].index : a[1].index - b[1].index).slice(0, 12);
    fEl.innerHTML = sorted.map(([field, f]) => `<div class="ai-row${order.value === "asc" ? " low" : ""}"><span title="${field}">${field}<small>puesto ${f.rank} de ${f.total}</small></span><em><i data-w="${15 + (f.index - min) / (max - min) * 85}%"></i></em><b>${f.index.toFixed(2)}</b></div>`).join("");
    animateBars(fEl);
  };
  order.addEventListener("change", renderFields);
  renderFields();
  const section = document.querySelector("#ia");
  const observer = new IntersectionObserver(entries => { if (entries.some(e => e.isIntersecting)) { animateBars(gEl); observer.disconnect(); } }, { threshold: 0.2 });
  observer.observe(section);
}

function sparkline(row) {
  const W = 300, H = 90, pad = 14;
  const pts = YEARS.map((y, i) => [i, row.years[y]]).filter(([, v]) => Number.isFinite(v));
  const all = [...pts.map(p => p[1]), row.low, row.high];
  const min = Math.min(...all), max = Math.max(...all);
  const x = i => pad + i * (W - 2 * pad) / 5, y = v => pad + (max - v) / (max - min || 1) * (H - 2 * pad - 10);
  const line = pts.map(([i, v]) => `${x(i)},${y(v)}`).join(" ");
  const last = pts[pts.length - 1];
  const labels = [...YEARS, "2027"].map((label, i) => `<text class="chart-label" x="${x(i)}" y="${H - 1}" text-anchor="middle">${label.slice(2)}</text>`).join("");
  return `<svg class="career-spark" viewBox="0 0 ${W} ${H}"><line class="spark-band" x1="${x(5)}" x2="${x(5)}" y1="${y(row.high)}" y2="${y(row.low)}"/><polyline class="spark-line" points="${line}"/><line class="spark-pred" x1="${x(last[0])}" y1="${y(last[1])}" x2="${x(5)}" y2="${y(row.prediction)}"/>${pts.map(([i, v]) => `<circle cx="${x(i)}" cy="${y(v)}" r="3.5"/>`).join("")}<circle class="pred" cx="${x(5)}" cy="${y(row.prediction)}" r="5"/>${labels}</svg>`;
}

function setupAccess() {
  const fc = state.data.forecast, sigma = fc.sigma;
  const noteInput = document.querySelector("#acc-note"), uni = document.querySelector("#acc-uni"), search = document.querySelector("#acc-search");
  const lists = { safe: document.querySelector("#acc-safe"), fair: document.querySelector("#acc-fair"), hard: document.querySelector("#acc-hard") };
  const probability = (row, note) => row.prediction <= 5.0001 ? (note >= 5 ? 1 : 0) : normCdf((note - row.prediction) / sigma);
  let selected = null;
  const items = fc.rows.map((row, i) => {
    const el = document.createElement("button");
    el.type = "button"; el.className = "acc-item";
    el.innerHTML = `<strong>${row.degree}</strong><span class="acc-meta">${row.university} · ${row.campus} · corte 2026: ${row.years["2026"]?.toFixed(2) ?? "—"} → 2027 ≈ ${row.prediction.toFixed(2)}</span><span class="acc-prob"><span><i></i></span><b></b></span>`;
    el.addEventListener("click", () => select(i));
    return { row, el, tier: null };
  });
  const select = i => {
    selected = i;
    items.forEach((item, k) => item.el.classList.toggle("selected", k === i));
    const row = fc.rows[i];
    document.querySelector("#career-head").innerHTML = `<div><span class="sim-kicker">Salidas profesionales · ${row.field || "sin campo"}</span><h3>${row.degree}</h3><p>${row.university} · ${row.campus} · nota de corte 2027 estimada ${row.prediction.toFixed(2)} (80 %: ${row.low.toFixed(1)}–${row.high.toFixed(1)})${row.fieldSalary ? ` · cotización media del campo ${money(row.fieldSalary)}/año` : ""}</p></div>${sparkline(row)}`;
    const body = document.querySelector("#career-body");
    body.innerHTML = careersHtml(row.field);
    animateBars(body);
  };
  const update = () => {
    const note = Number(noteInput.value), q = search.value.trim().toLocaleLowerCase("es");
    document.querySelector("#acc-note-value").textContent = note.toFixed(2);
    noteInput.style.setProperty("--p", `${(note - 5) / 9 * 100}%`);
    const counts = { safe: 0, fair: 0, hard: 0 };
    const visible = items.filter(({ row }) => (uni.value === "all" || row.university === uni.value) && `${row.degree} ${row.campus} ${row.university}`.toLocaleLowerCase("es").includes(q));
    items.forEach(item => { if (!visible.includes(item)) { item.el.remove(); item.tier = null; } });
    visible.map(item => ({ item, p: probability(item.row, note) }))
      .sort((a, b) => b.p - a.p || b.item.row.prediction - a.item.row.prediction)
      .forEach(({ item, p }) => {
        const tier = p >= 0.8 ? "safe" : p >= 0.3 ? "fair" : "hard";
        counts[tier]++;
        if (item.tier !== tier) { item.el.classList.remove("moved"); void item.el.offsetWidth; if (item.tier) item.el.classList.add("moved"); item.tier = tier; }
        lists[tier].appendChild(item.el);
        item.el.querySelector(".acc-prob i").style.width = `${p * 100}%`;
        item.el.querySelector(".acc-prob b").textContent = `${Math.round(p * 100)} %`;
      });
    Object.entries(counts).forEach(([tier, n]) => {
      document.querySelector(`#acc-n-${tier}`).textContent = n;
      const empty = lists[tier].querySelector(".acc-empty");
      if (n === 0 && !empty) lists[tier].insertAdjacentHTML("beforeend", `<div class="acc-empty">Ningún grado en este grupo.</div>`);
      if (n > 0 && empty) empty.remove();
    });
  };
  [noteInput, search].forEach(el => el.addEventListener("input", update));
  uni.addEventListener("change", update);
  document.querySelector("#acc-footnote").textContent = `Predicción 2027 = nota del último año: en el backtest (predecir 2025 y 2026 con los años previos) ninguna tendencia la mejoró. Error medio en 2026: ±${fc.maeLastYear.toFixed(2)} puntos. Probabilidad aproximada suponiendo error normal (σ = ${sigma.toFixed(2)}). Solo ${fc.rows.length} grados × campus con serie contrastada en fuente secundaria; no es la nota oficial.`;
  update();
  const start = fc.rows.findIndex(row => row.field === "Informática");
  select(start >= 0 ? start : 0);
}

function renderResiduals() {
  const fields = state.data.model.fields.map(f => ({ ...f, residual: f.salary - f.prediction })).sort((a, b) => b.residual - a.residual);
  const top = fields.slice(0, 7), bottom = fields.slice(-7);
  const max = Math.max(...[...top, ...bottom].map(f => Math.abs(f.residual)));
  const row = f => `<div class="res-row" title="${f.field} · ${f.branch}\nNota ${f.note.toFixed(2)} · real ${money(f.salary)} · esperado ${money(f.prediction)}\n${f.degrees}"><span class="res-name">${f.field}</span><span class="res-neg">${f.residual < 0 ? `<i data-w="${-f.residual / max * 100}%"></i>` : ""}</span><span class="res-pos">${f.residual > 0 ? `<i data-w="${f.residual / max * 100}%"></i>` : ""}</span><b>${f.residual > 0 ? "+" : "−"}${money(Math.abs(f.residual))}</b></div>`;
  const container = document.querySelector("#residual-chart");
  container.innerHTML = top.map(row).join("") + `<div class="res-sep"></div>` + bottom.map(row).join("");
  const observer = new IntersectionObserver(entries => { if (entries.some(e => e.isIntersecting)) { animateBars(container); observer.disconnect(); } }, { threshold: 0.3 });
  observer.observe(container);
}

const BRANCH_COLORS = {
  "Artes y Humanidades": "#8e6bbf",
  "Ciencias": "#d99a2b",
  "Ciencias Sociales y Jurídicas": "#ef796d",
  "Ciencias de la Salud": "#2f8fd8",
  "Ingeniería y Arquitectura": "#1b998b",
};

function setupSimulator(model) {
  const c = coefficients("M3");
  const mae = model.summary.find(row => row.code === "M3").mae;
  const fields = model.fields;
  const branches = [...new Set(fields.map(f => f.branch))].sort((a, b) => a.localeCompare(b, "es"));
  const color = b => BRANCH_COLORS[b] || "#1b998b";
  const offset = b => c.intercepto + (c[`rama: ${b}`] || 0);
  const W = 640, H = 330, pad = { l: 58, r: 22, t: 22, b: 42 }, X0 = 5, X1 = 14;
  const candidates = [...fields.map(f => f.salary), ...branches.flatMap(b => [offset(b) + c.nota * X0 - mae, offset(b) + c.nota * X1 + mae])];
  const Y0 = Math.floor(Math.min(...candidates) / 2000) * 2000, Y1 = Math.ceil(Math.max(...candidates) / 2000) * 2000;
  const x = v => pad.l + (v - X0) / (X1 - X0) * (W - pad.l - pad.r);
  const y = v => pad.t + (Y1 - v) / (Y1 - Y0) * (H - pad.t - pad.b);
  const yTicks = Array.from({ length: 5 }, (_, i) => Y0 + i * (Y1 - Y0) / 4);
  const grid = yTicks.map(v => `<line class="gridline" x1="${pad.l}" x2="${W - pad.r}" y1="${y(v)}" y2="${y(v)}"/><text class="chart-label" x="${pad.l - 8}" y="${y(v) + 4}" text-anchor="end">${Math.round(v / 1000)}k €</text>`).join("");
  const xTicks = Array.from({ length: X1 - X0 + 1 }, (_, i) => X0 + i).map(v => `<text class="chart-label" x="${x(v)}" y="${H - 22}" text-anchor="middle">${v}</text>`).join("");
  const dots = fields.map((f, i) => `<circle class="sim-field" data-i="${i}" cx="${x(f.note)}" cy="${y(f.salary)}" r="5"><title>${f.field} (${f.branch})\nNota ${f.note.toFixed(2)} · ${money(f.salary)}</title></circle>`).join("");
  document.querySelector("#sim-chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">${grid}${xTicks}<text class="axis-title" x="${(W + pad.l) / 2}" y="${H - 4}" text-anchor="middle">Nota de corte</text><polygon class="sim-band"/>${dots}<line class="sim-line"/><line class="sim-guide sim-gx"/><line class="sim-guide sim-gy"/><circle class="sim-halo" r="9"/><circle class="sim-marker" r="9" stroke="#fff" stroke-width="3"/></svg>`;
  const svg = document.querySelector("#sim-chart svg");
  const el = sel => svg.querySelector(sel);
  const card = document.querySelector(".simulator-card"), noteInput = document.querySelector("#sim-note"), playButton = document.querySelector("#sim-play");
  const salaries = fields.map(f => f.salary).sort((a, b) => a - b);
  const sMin = salaries[0], sMax = salaries[salaries.length - 1], median = salaries[Math.floor(salaries.length / 2)];
  const pct = v => Math.max(0, Math.min(100, (v - sMin) / (sMax - sMin) * 100));
  document.querySelector("#sim-min").textContent = money(sMin);
  document.querySelector("#sim-max").textContent = money(sMax);
  document.querySelector("#sim-median").style.left = `${pct(median)}%`;
  document.querySelector("#sim-median").title = `Mediana de los campos: ${money(median)}`;

  const target = { branch: branches.includes("Ingeniería y Arquitectura") ? "Ingeniería y Arquitectura" : branches[0], note: Number(noteInput.value) };
  const shown = { a: offset(target.branch), note: target.note };
  let frame = null, playing = null;

  const pills = document.querySelector("#sim-branches");
  pills.innerHTML = branches.map(b => `<button type="button" class="sim-branch" style="--c:${color(b)}" data-branch="${b}">${b}</button>`).join("");

  const paintBranch = () => {
    const col = color(target.branch);
    card.style.setProperty("--sim", col);
    pills.querySelectorAll(".sim-branch").forEach(btn => btn.classList.toggle("active", btn.dataset.branch === target.branch));
    svg.querySelectorAll(".sim-field").forEach(dot => {
      const f = fields[dot.dataset.i], on = f.branch === target.branch;
      dot.style.fill = on ? color(f.branch) : "#b9c4c6";
      dot.style.opacity = on ? 0.95 : 0.25;
      dot.setAttribute("r", on ? 6.5 : 4);
    });
    el(".sim-line").style.stroke = col;
    el(".sim-band").style.fill = col + "22";
    svg.querySelectorAll(".sim-guide").forEach(g => g.style.stroke = col);
    el(".sim-marker").style.fill = col;
    el(".sim-halo").style.fill = col;
    const near = fields.filter(f => f.branch === target.branch).sort((p, q) => Math.abs(p.note - target.note) - Math.abs(q.note - target.note))[0];
    document.querySelector("#sim-near-name").textContent = near ? near.field : "—";
    document.querySelector("#sim-near-meta").textContent = near ? `Nota ${near.note.toFixed(2)} · ${money(near.salary)} reales en 2024` : "";
    svg.querySelectorAll(".sim-field").forEach(dot => { if (near && fields[dot.dataset.i] === near) dot.setAttribute("r", 9); });
  };

  const draw = () => {
    const value = shown.a + c.nota * shown.note;
    const line = v => shown.a + c.nota * v;
    el(".sim-band").setAttribute("points", [[X0, line(X0) + mae], [X1, line(X1) + mae], [X1, line(X1) - mae], [X0, line(X0) - mae]].map(([px, py]) => `${x(px)},${y(py)}`).join(" "));
    Object.entries({ x1: x(X0), y1: y(line(X0)), x2: x(X1), y2: y(line(X1)) }).forEach(([k, v]) => el(".sim-line").setAttribute(k, v));
    Object.entries({ x1: x(shown.note), y1: y(value), x2: x(shown.note), y2: H - pad.b }).forEach(([k, v]) => el(".sim-gx").setAttribute(k, v));
    Object.entries({ x1: pad.l, y1: y(value), x2: x(shown.note), y2: y(value) }).forEach(([k, v]) => el(".sim-gy").setAttribute(k, v));
    ["sim-marker", "sim-halo"].forEach(cls => { el(`.${cls}`).setAttribute("cx", x(shown.note)); el(`.${cls}`).setAttribute("cy", y(value)); });
    document.querySelector("#sim-result").textContent = money(value);
    document.querySelector("#sim-month").textContent = `≈ ${money(value / 12)} al mes · margen ±${money(mae)}`;
    document.querySelector("#sim-pin").style.left = `${pct(value)}%`;
    const diff = value - median;
    document.querySelector("#sim-delta").textContent = `${diff >= 0 ? "+" : "−"}${money(Math.abs(diff))} vs. mediana`;
    noteInput.style.setProperty("--p", `${(shown.note - X0) / (X1 - X0) * 100}%`);
    document.querySelector("#sim-note-value").textContent = shown.note.toFixed(1);
  };

  const tick = () => {
    const ta = offset(target.branch);
    shown.a += (ta - shown.a) * 0.14;
    shown.note += (target.note - shown.note) * 0.2;
    draw();
    if (Math.abs(ta - shown.a) > 1 || Math.abs(target.note - shown.note) > 0.002) frame = requestAnimationFrame(tick);
    else { shown.a = ta; shown.note = target.note; draw(); frame = null; }
  };
  const animate = () => { if (!frame) frame = requestAnimationFrame(tick); };

  const stop = () => { clearInterval(playing); playing = null; playButton.textContent = "▶"; };
  pills.addEventListener("click", event => {
    const btn = event.target.closest(".sim-branch");
    if (!btn) return;
    target.branch = btn.dataset.branch; paintBranch(); animate();
  });
  noteInput.addEventListener("input", () => { stop(); target.note = Number(noteInput.value); paintBranch(); animate(); });
  playButton.addEventListener("click", () => {
    if (playing) return stop();
    playButton.textContent = "❚❚";
    if (target.note >= X1 - 0.1) target.note = X0;
    playing = setInterval(() => {
      target.note = Math.min(X1, +(target.note + 0.1).toFixed(2));
      noteInput.value = target.note;
      paintBranch(); animate();
      if (target.note >= X1) stop();
    }, 70);
  });

  paintBranch();
  draw();
}

async function init() {
  state.data = window.__GPR_DATA__ || await fetch("/api/data", { cache: "no-store" }).then(response => response.json());
  const notes = state.data.notes, salaries = state.data.salaries;
  const verified = notes.filter(row => row.status === "CONTRASTADO_SECUNDARIA");
  const references = notes.filter(row => row.averageType === "reference_unverified");
  const fields = salaries.filter(row => row.level === "campo_detallado");
  document.querySelector("#kpi-notes").textContent = notes.length;
  document.querySelector("#kpi-verified").textContent = verified.length;
  document.querySelector("#kpi-reference").textContent = references.length;
  document.querySelector("#kpi-salaries").textContent = salaries.length;
  document.querySelector("#kpi-fields").textContent = fields.length;
  const areas = new Set(salaries.filter(row => row.level === "ambito_amplio").map(row => row.field));
  [...new Set(notes.map(row => row.university))].sort().forEach(value => document.querySelector("#university-filter").insertAdjacentHTML("beforeend", `<option>${value}</option>`));
  [...areas].sort().forEach(value => document.querySelector("#salary-filter").insertAdjacentHTML("beforeend", `<option>${value}</option>`));
  state.salaryField = [...areas].sort()[0];
  document.querySelector("#salary-filter").value = state.salaryField;
  document.querySelector("#university-filter").addEventListener("change", event => { state.university = event.target.value; updateNotes(); });
  document.querySelector("#salary-filter").addEventListener("change", event => { state.salaryField = event.target.value; updateSalary(); });
  document.querySelector("#field-sort").addEventListener("change", event => { state.fieldSort = event.target.value; updateFields(); });
  updateNotes(); updateSalary(); updateFields();
  updateExploration();
  updateModel();
  setupAccess();
  renderAI();
}
init().catch(error => { document.querySelector("main").insertAdjacentHTML("afterbegin", `<p style="padding:20px;color:#b33">No se han podido cargar los datos: ${error.message}</p>`); });
