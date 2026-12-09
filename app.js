/* ============================================================
   PIB Trimestral de México — dashboard behaviour
   Vanilla JS + hand-built SVG. No runtime dependencies.
   ============================================================ */
(() => {
  "use strict";

  const DATA = window.PIB_DATA;
  if (!DATA) {
    console.error("No se encontró window.PIB_DATA. Revisa data/pib-data.js.");
    return;
  }

  const NS = "http://www.w3.org/2000/svg";
  const MINUS = "−";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const nf1 = new Intl.NumberFormat("es-MX", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const nf2 = new Intl.NumberFormat("es-MX", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const nf0 = new Intl.NumberFormat("es-MX", { maximumFractionDigits: 0 });

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  function pct(value, digits = 1, signed = false) {
    if (!Number.isFinite(value)) return "—";
    const abs = Number.isFinite(value) ? Math.abs(value) : 0;
    const text = (digits === 1 ? nf1 : digits === 2 ? nf2 : nf0).format(abs);
    const sign = value < 0 ? MINUS : signed && value > 0 ? "+" : "";
    return `${sign}${text}%`;
  }

  function pctAbs(value, digits = 1) {
    if (!Number.isFinite(value)) return "—";
    return `${(digits === 1 ? nf1 : nf2).format(Math.abs(value))}%`;
  }

  function pp(value, digits = 1, signed = true) {
    if (!Number.isFinite(value)) return "—";
    const abs = Math.abs(value);
    const text = (digits === 1 ? nf1 : nf2).format(abs);
    const sign = value < 0 ? MINUS : signed && value > 0 ? "+" : "";
    return `${sign}${text} pp`;
  }

  function billions(level, digits = 2) {
    if (!Number.isFinite(level)) return "—";
    return (digits === 1 ? nf1 : nf2).format(level / 1e6);
  }

  function quarterLabel(q) {
    const m = /^(\d{4})Q([1-4])$/.exec(q || "");
    return m ? `${m[2]}T ${m[1]}` : q;
  }

  function deltaArrow(value) {
    if (value > 0) return "▲";
    if (value < 0) return "▼";
    return "=";
  }

  function deltaClass(value) {
    if (value > 0) return "delta-up";
    if (value < 0) return "delta-down";
    return "";
  }

  function svgEl(tag, attrs = {}, text) {
    const el = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (value === null || value === undefined) continue;
      el.setAttribute(key, String(value));
    }
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function append(parent, ...children) {
    for (const child of children) {
      if (child) parent.appendChild(child);
    }
    return parent;
  }

  function removeAll(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function niceStep(raw) {
    const mag = 10 ** Math.floor(Math.log10(raw));
    const norm = raw / mag;
    const step = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10;
    return step * mag;
  }

  function ticksAndDomain(min, max, count = 4) {
    if (!Number.isFinite(min) || !Number.isFinite(max) || min === max) {
      return { lo: -1, hi: 1, ticks: [-1, 0, 1] };
    }
    const step = niceStep((max - min) / count);
    const lo = Math.floor(min / step) * step;
    const hi = Math.ceil(max / step) * step;
    const ticks = [];
    for (let v = lo; v <= hi + step * 1e-6; v += step) ticks.push(Number(v.toFixed(8)));
    return { lo, hi, ticks };
  }

  function fmtTick(value, step) {
    const abs = Math.abs(value);
    const digits = step < 0.1 ? 2 : step < 1 ? (Math.abs(step * 10 - Math.round(step * 10)) < 1e-9 ? 1 : 2) : 0;
    const text = new Intl.NumberFormat("es-MX", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(abs);
    return `${value < 0 ? MINUS : ""}${text}`;
  }

  // ----------------------------------------------------------
  // Editorial copy
  // ----------------------------------------------------------
  const latest = DATA.latest;
  const lastIndex = DATA.quarters.length - 1;
  const comp = Object.fromEntries(DATA.composition.map((c) => [c.key, c]));

  function bestSinceSentence() {
    for (let i = lastIndex - 1; i >= 0; i -= 1) {
      const value = DATA.total.yoy[i];
      if (Number.isFinite(value) && value > latest.yoy) {
        return `Su mejor registro desde el ${quarterLabel(DATA.quarters[i])}.`;
      }
    }
    return "Su mejor registro de la serie.";
  }

  function growthSentence(name, value, verbs) {
    if (!Number.isFinite(value)) return "";
    return `${name} ${value >= 0 ? verbs[0] : verbs[1]} ${pctAbs(value)}`;
  }

  function setHeroCopy() {
    const headline = $("#headline");
    const deck = $("#deck");
    if (headline) {
      if (latest.yoy >= 0) {
        const verb = latest.yoy >= latest.prevYoy ? "acelera a" : "avanza";
        headline.textContent = `El PIB mexicano ${verb} ${pct(latest.yoy)} anual en el tercer trimestre`;
      } else {
        headline.textContent = `El PIB mexicano cae ${pctAbs(latest.yoy)} anual en el tercer trimestre`;
      }
    }
    if (deck) {
      const services = growthSentence("Los servicios", comp.terciarias.yoy, ["crecieron", "cayeron"]);
      const industry = growthSentence("la industria", comp.secundarias.yoy, ["creció", "cayó"]);
      const primary = growthSentence("las actividades primarias", comp.primarias.yoy, ["avanzaron", "retrocedieron"]);
      const ytd = latest.ytd >= 0
        ? `acumula un alza de ${pctAbs(latest.ytd)}`
        : `acumula una caída de ${pctAbs(latest.ytd)}`;
      deck.textContent = `${bestSinceSentence()} ${services} y ${industry}; ${primary}. En lo que va de 2026, la economía ${ytd}.`;
    }
  }

  // ----------------------------------------------------------
  // Headline figures
  // ----------------------------------------------------------
  function setHeroFigure() {
    const value = $("#hero-value");
    const delta = $("#hero-delta");
    if (value) {
      value.innerHTML = `${pct(latest.yoy).replace("%", "")}<span>%</span>`;
    }
    if (delta) {
      const diff = latest.yoy - latest.prevYoy;
      delta.innerHTML = `<span class="${deltaClass(diff)}">${deltaArrow(diff)} ${pp(diff)}</span> frente al ${quarterLabel(DATA.quarters[lastIndex - 1])}`;
    }
  }

  function setKpis() {
    const real = $("#kpi-real");
    const ytd = $("#kpi-ytd");
    const nominal = $("#kpi-nominal");
    if (real) real.textContent = billions(latest.real);
    if (ytd) ytd.textContent = pct(latest.ytd, 1, true);
    if (nominal) nominal.textContent = billions(latest.nominal);

    const realDelta = $("#kpi-real-delta");
    if (realDelta) {
      realDelta.innerHTML = `<span class="${deltaClass(latest.yoy)}">${deltaArrow(latest.yoy)} ${pct(latest.yoy, 1, true)}</span> vs ${quarterLabel(DATA.quarters[lastIndex - 4])}`;
    }

    const ytdDelta = $("#kpi-ytd-delta");
    if (ytdDelta) {
      const diff = latest.ytd - latest.ytdPrevious;
      ytdDelta.innerHTML = `<span class="${deltaClass(diff)}">${deltaArrow(diff)} ${pp(diff)}</span> vs el mismo periodo de 2025`;
    }

    const nominalDelta = $("#kpi-nominal-delta");
    if (nominalDelta) {
      nominalDelta.innerHTML = `<span class="${deltaClass(latest.nominalYoy)}">${deltaArrow(latest.nominalYoy)} ${pct(latest.nominalYoy, 1, true)}</span> vs ${quarterLabel(DATA.quarters[lastIndex - 4])}`;
    }
  }

  // ----------------------------------------------------------
  // SVG helpers
  // ----------------------------------------------------------
  function linePath(values, x, y) {
    let d = "";
    values.forEach((value, i) => {
      if (!Number.isFinite(value)) return;
      d += `${d ? "L" : "M"}${x(i).toFixed(2)},${y(value).toFixed(2)}`;
    });
    return d;
  }

  function areaPath(values, x, y, baseline) {
    const pts = [];
    values.forEach((v, i) => {
      if (Number.isFinite(v)) pts.push([x(i), y(v)]);
    });
    if (!pts.length) return "";
    const first = pts[0];
    const last = pts[pts.length - 1];
    let d = `M${first[0].toFixed(2)},${baseline.toFixed(2)} L${first[0].toFixed(2)},${first[1].toFixed(2)}`;
    for (let i = 1; i < pts.length; i += 1) d += ` L${pts[i][0].toFixed(2)},${pts[i][1].toFixed(2)}`;
    d += ` L${last[0].toFixed(2)},${baseline.toFixed(2)} Z`;
    return d;
  }

  function roundedBarPath(x0, x1, y, height, radius = 3) {
    if (Math.abs(x1 - x0) < 0.5) return "";
    const r = Math.min(radius, Math.abs(x1 - x0), height / 2);
    if (x1 > x0) {
      return `M${x0},${y} H${x1 - r} Q${x1},${y} ${x1},${y + r} V${y + height - r} Q${x1},${y + height} ${x1 - r},${y + height} H${x0} Z`;
    }
    return `M${x0},${y} H${x1 + r} Q${x1},${y} ${x1},${y + r} V${y + height - r} Q${x1},${y + height} ${x1 + r},${y + height} H${x0} Z`;
  }

  function makeTip(container) {
    let tip = $(".chart-tip", container);
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "chart-tip";
      tip.hidden = true;
      container.appendChild(tip);
    }
    return tip;
  }

  function placeTip(tip, container, x, y, forceBelow = false) {
    tip.hidden = false;
    const width = container.clientWidth || 0;
    const tipWidth = tip.offsetWidth || 150;
    const left = clamp(x, tipWidth / 2 + 8, Math.max(tipWidth / 2 + 8, width - tipWidth / 2 - 8));
    tip.style.left = `${left}px`;
    tip.style.top = `${y}px`;
    tip.style.transform = forceBelow || y < 86
      ? "translate(-50%, 14px)"
      : "translate(-50%, calc(-100% - 13px))";
  }

  function hideTip(tip) {
    if (tip) tip.hidden = true;
  }

  function tipPeriod(text) {
    const span = document.createElement("span");
    span.className = "chart-tip__period";
    span.textContent = text;
    return span;
  }

  function tipValue(text) {
    const span = document.createElement("span");
    span.className = "chart-tip__value";
    span.textContent = text;
    return span;
  }

  function tipRow(label, value) {
    const row = document.createElement("div");
    row.className = "chart-tip__row";
    const l = document.createElement("span");
    l.textContent = label;
    const b = document.createElement("b");
    b.textContent = value;
    append(row, l, b);
    return row;
  }

  // ----------------------------------------------------------
  // Sparklines
  // ----------------------------------------------------------
  function renderSpark(container, values, opts = {}) {
    if (!container) return;
    const width = container.clientWidth;
    const height = container.clientHeight;
    if (!width || !height) return;
    removeAll(container);

    const clean = values.filter((v) => Number.isFinite(v));
    if (clean.length < 2) return;

    const pad = 2.5;
    const min = Math.min(...clean, 0);
    const max = Math.max(...clean, 0);
    const span = max - min || 1;
    const x = (i) => pad + (i * (width - pad * 2)) / (values.length - 1);
    const y = (v) => height - pad - ((v - min) / span) * (height - pad * 2);

    const svg = svgEl("svg", {
      class: "spark-svg",
      viewBox: `0 0 ${width} ${height}`,
      width,
      height,
      "aria-hidden": "true",
      focusable: "false",
    });

    const area = svgEl("path", {
      class: "spark-area",
      d: areaPath(values, x, y, height - pad),
    });
    const zeroY = y(0);
    if (min < 0 && max > 0) {
      append(svg, svgEl("line", {
        class: "spark-zero",
        x1: pad,
        x2: width - pad,
        y1: zeroY,
        y2: zeroY,
      }));
    }
    const path = svgEl("path", {
      class: "spark-line",
      d: linePath(values.map((v) => v), (i) => x(i), (v) => y(v)),
    });
    const lastV = values[values.length - 1];
    const dot = svgEl("circle", {
      class: "spark-dot",
      cx: x(values.length - 1),
      cy: y(lastV),
      r: 2.6,
    });
    append(svg, area, path, dot);
    container.appendChild(svg);
  }

  function mountSpark(id, values) {
    const node = document.getElementById(id);
    if (!node) return;
    let lastWidth = -1;
    let lastHeight = -1;
    const run = () => {
      const w = node.clientWidth;
      const h = node.clientHeight;
      if (!w || !h || (Math.abs(w - lastWidth) < 1 && Math.abs(h - lastHeight) < 1)) return;
      lastWidth = w;
      lastHeight = h;
      renderSpark(node, values);
    };
    new ResizeObserver(() => requestAnimationFrame(run)).observe(node);
    run();
  }

  // ----------------------------------------------------------
  // Main growth chart
  // ----------------------------------------------------------
  function renderGrowth(node, width) {
    const compact = width < 560;
    const height = compact ? 300 : 338;
    const margin = {
      top: compact ? 26 : 30,
      right: compact ? 14 : 26,
      bottom: 28,
      left: compact ? 36 : 46,
    };
    const plotW = width - margin.left - margin.right;
    const plotH = height - margin.top - margin.bottom;
    const values = DATA.long.total;
    const quarters = DATA.long.quarters;
    const count = values.length;
    const step = plotW / (count - 1);
    const min = -25;
    const max = 25;
    const x = (i) => margin.left + i * step;
    const y = (v) => margin.top + ((max - v) / (max - min)) * plotH;

    const svg = svgEl("svg", {
      viewBox: `0 0 ${width} ${height}`,
      width,
      height,
      focusable: "false",
    });

    // recession bands
    const bandDefinitions = [
      { from: "1994Q4", to: "1995Q4", label: "1995" },
      { from: "2008Q4", to: "2009Q4", label: "2009" },
      { from: "2020Q2", to: "2020Q4", label: "2020" },
    ];
    const qIndex = new Map(quarters.map((q, i) => [q, i]));
    for (const band of bandDefinitions) {
      const a = qIndex.get(band.from);
      const b = qIndex.get(band.to);
      if (a === undefined || b === undefined) continue;
      const bx = x(a) - step * 0.5;
      const bw = x(b) - x(a) + step;
      append(svg,
        svgEl("rect", { class: "band", x: bx, y: margin.top, width: bw, height: plotH }),
        svgEl("text", {
          class: "band-label",
          x: bx + bw / 2,
          y: margin.top + 11,
          "text-anchor": "middle",
        }, band.label)
      );
    }

    // axis title
    append(svg, svgEl("text", {
      class: "axis-title",
      x: margin.left,
      y: 13,
    }, "Variación anual, %"));

    // grid + y labels
    const ticks = [-20, -10, 0, 10, 20];
    for (const tick of ticks) {
      const ty = y(tick);
      append(svg, svgEl("line", {
        class: tick === 0 ? "zero-line" : "grid-line",
        x1: margin.left,
        x2: width - margin.right,
        y1: ty,
        y2: ty,
      }));
      append(svg, svgEl("text", {
        class: "axis-label",
        x: margin.left - 8,
        y: ty + 3.5,
        "text-anchor": "end",
      }, `${tick < 0 ? MINUS : ""}${Math.abs(tick)}`));
    }

    // x labels
    const yearTicks = [1985, 1995, 2005, 2015, 2025];
    for (const year of yearTicks) {
      const i = (year - 1981) * 4;
      if (i < 0 || i >= count) continue;
      append(svg, svgEl("text", {
        class: "axis-label",
        x: x(i),
        y: height - 8,
        "text-anchor": "middle",
      }, String(year)));
    }

    // line
    append(svg, svgEl("path", {
      class: "area-line",
      d: linePath(values, (i) => x(i), (v) => y(v)),
    }));

    // endpoint
    const endX = x(count - 1);
    const endY = y(values[count - 1]);
    append(svg,
      svgEl("circle", { class: "end-dot", cx: endX, cy: endY, r: 4.5 }),
      svgEl("text", {
        class: "end-period",
        x: endX - 10,
        y: endY - 22,
        "text-anchor": "end",
      }, quarterLabel(quarters[count - 1])),
      svgEl("text", {
        class: "end-value",
        x: endX - 10,
        y: endY - 7,
        "text-anchor": "end",
      }, pct(values[count - 1], 1, true))
    );

    // interactive layer
    const crosshair = svgEl("line", {
      class: "crosshair",
      x1: 0,
      x2: 0,
      y1: margin.top,
      y2: margin.top + plotH,
    });
    const hoverDot = svgEl("circle", { class: "hover-dot", cx: 0, cy: 0, r: 4.5 });
    const overlay = svgEl("rect", {
      class: "hit-area",
      x: margin.left,
      y: margin.top,
      width: plotW,
      height: plotH,
      tabindex: "0",
      role: "slider",
      "aria-label": "Crecimiento anual del PIB real de México, 1981 a 2026. Usa las flechas izquierda y derecha para recorrer los trimestres.",
      "aria-valuemin": "0",
      "aria-valuemax": String(count - 1),
      "aria-valuenow": String(count - 1),
      "aria-valuetext": `${quarterLabel(quarters[count - 1])}: ${pct(values[count - 1], 1, true)}`,
    });
    overlay.style.touchAction = "pan-y";
    append(svg, crosshair, hoverDot, overlay);

    node.appendChild(svg);
    const tip = makeTip(node);

    let current = count - 1;
    const shortOffset = DATA.long.quarters.length - DATA.total.real.length;

    function update(i) {
      current = clamp(i, 0, count - 1);
      const cx = x(current);
      const cy = y(values[current]);
      crosshair.setAttribute("x1", cx);
      crosshair.setAttribute("x2", cx);
      crosshair.style.opacity = "1";
      hoverDot.setAttribute("cx", cx);
      hoverDot.setAttribute("cy", cy);
      hoverDot.style.opacity = "1";
      overlay.setAttribute("aria-valuenow", String(current));
      overlay.setAttribute("aria-valuetext", `${quarterLabel(quarters[current])}: ${pct(values[current], 1, true)}`);

      removeAll(tip);
      append(tip,
        tipPeriod(quarterLabel(quarters[current])),
        tipValue(pct(values[current], 1, true))
      );
      const realIndex = current - shortOffset;
      if (realIndex >= 0 && Number.isFinite(DATA.total.real[realIndex])) {
        append(tip, tipRow("PIB real anualizado", `${billions(DATA.total.real[realIndex], 2)} billones`));
      }
      placeTip(tip, node, cx, cy, cy < 86);
    }

    function hide() {
      crosshair.style.opacity = "0";
      hoverDot.style.opacity = "0";
      hideTip(tip);
    }

    overlay.addEventListener("pointermove", (event) => {
      const rect = svg.getBoundingClientRect();
      const px = ((event.clientX - rect.left) / rect.width) * width;
      const i = Math.round((px - margin.left) / step);
      update(i);
    });
    overlay.addEventListener("pointerleave", hide);
    overlay.addEventListener("focus", () => update(current));
    overlay.addEventListener("blur", hide);
    overlay.addEventListener("keydown", (event) => {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        update(current + (event.key === "ArrowRight" ? 1 : -1));
      } else if (event.key === "Escape") {
        overlay.blur();
      }
    });
  }

  // ----------------------------------------------------------
  // Composition figure
  // ----------------------------------------------------------
  function renderComposition() {
    const bar = $("#segbar");
    const legend = $("#seglegend");
    const figure = $("#composition-figure");
    if (!bar || !legend || !figure) return;
    removeAll(bar);
    removeAll(legend);

    const tip = makeTip(figure);

    for (const item of DATA.composition) {
      const part = document.createElement("div");
      part.className = `segbar__part segbar__part--${item.key}`;
      part.style.flexGrow = String(item.share);
      part.tabIndex = 0;
      part.setAttribute("role", "img");
      part.setAttribute("aria-label", `${item.name}: ${pct(item.share)} del PIB. Variación anual: ${pct(item.yoy, 1, true)}.`);

      bar.appendChild(part);

      const show = () => {
        removeAll(tip);
        append(tip,
          tipPeriod(item.name),
          tipValue(`${pct(item.share)} del PIB`),
          tipRow("Variación anual", pct(item.yoy, 1, true))
        );
        const pr = part.getBoundingClientRect();
        const fr = figure.getBoundingClientRect();
        placeTip(tip, figure, pr.left - fr.left + pr.width / 2, pr.top - fr.top, false);
      };
      const hide = () => hideTip(tip);
      part.addEventListener("pointerenter", show);
      part.addEventListener("pointerleave", hide);
      part.addEventListener("focus", show);
      part.addEventListener("blur", hide);

      const li = document.createElement("li");
      li.className = "seglegend__item";
      const swatch = document.createElement("span");
      swatch.className = `seglegend__swatch seglegend__swatch--${item.key}`;
      swatch.setAttribute("aria-hidden", "true");
      const name = document.createElement("span");
      name.className = "seglegend__name";
      name.textContent = item.name;
      const small = document.createElement("small");
      small.textContent = `${pct(item.yoy, 1, true)} anual`;
      name.appendChild(small);
      const shareValue = document.createElement("span");
      shareValue.className = "seglegend__share";
      shareValue.textContent = pct(item.share);
      append(li, swatch, name, shareValue);
      legend.appendChild(li);
    }

    const insight = $("#composition-insight");
    if (insight) {
      const services = comp.terciarias;
      insight.textContent = `Los servicios concentran ${pct(services.share)} del PIB y crecen ${pctAbs(services.yoy)} anual.`;
    }
  }

  function mountComposition() {
    const figure = $("#composition-figure");
    if (!figure) return;
    let lastWidth = -1;
    const run = () => {
      const w = figure.clientWidth;
      if (!w || Math.abs(w - lastWidth) < 1) return;
      lastWidth = w;
      renderComposition();
    };
    new ResizeObserver(() => requestAnimationFrame(run)).observe(figure);
    run();
  }

  // ----------------------------------------------------------
  // Sector contributions
  // ----------------------------------------------------------
  const SHORT_NAMES = {
    primarias: "Actividades primarias",
    mineria: "Minería",
    energia: "Energía eléctrica",
    construccion: "Construcción",
    manufacturas: "Manufacturas",
    comercio: "Comercio",
    transportes: "Transportes",
    informacion: "Información",
    finanzas: "Servicios financieros",
    inmobiliarios: "Inmobiliarios",
    profesionales: "Servs. profesionales",
    educacion_salud: "Educación y salud",
    recreacion_turismo: "Turismo y recreación",
    otros_gobierno: "Gobierno y otros",
    impuestos: "Impuestos netos",
  };

  function orderedSectors() {
    const activities = DATA.sectors
      .filter((s) => s.key !== "impuestos" && Number.isFinite(s.contribution))
      .sort((a, b) => b.contribution - a.contribution);
    const taxes = DATA.sectors.find((s) => s.key === "impuestos");
    return taxes ? [...activities, taxes] : activities;
  }

  function renderSectors(node, width) {
    const compact = width < 560;
    const rows = orderedSectors();
    const rowH = compact ? 27 : 28;
    const margin = {
      top: 22,
      right: compact ? 42 : 56,
      bottom: 30,
      left: compact ? 136 : 172,
    };
    const height = margin.top + rows.length * rowH + margin.bottom;
    const plotW = width - margin.left - margin.right;

    const contributions = rows.map((s) => s.contribution);
    const rawMin = Math.min(0, ...contributions);
    const rawMax = Math.max(0, ...contributions);
    const pad = (rawMax - rawMin) * 0.08 || 0.1;
    const { lo, hi, ticks } = ticksAndDomain(rawMin - pad, rawMax + pad, 4);
    const stepX = hi - lo || 1;
    const x = (v) => margin.left + ((v - lo) / stepX) * plotW;
    const zeroX = x(0);

    const svg = svgEl("svg", {
      viewBox: `0 0 ${width} ${height}`,
      width,
      height,
      role: "list",
      "aria-label": "Contribución de las actividades económicas al crecimiento anual del PIB en el tercer trimestre de 2026",
      focusable: "false",
    });

    // vertical grid
    for (const tick of ticks) {
      append(svg, svgEl("line", {
        class: tick === 0 ? "zero-line" : "grid-line",
        x1: x(tick),
        x2: x(tick),
        y1: margin.top - 4,
        y2: height - margin.bottom,
      }));
    }

    append(svg, svgEl("line", {
      class: "grid-line",
      x1: margin.left,
      x2: width - margin.right,
      y1: height - margin.bottom,
      y2: height - margin.bottom,
    }));

    // x-axis labels
    const stepTicks = ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : 1;
    for (const tick of ticks) {
      append(svg, svgEl("text", {
        class: "axis-label",
        x: x(tick),
        y: height - 9,
        "text-anchor": "middle",
      }, fmtTick(tick, stepTicks)));
    }
    append(svg, svgEl("text", {
      class: "axis-title",
      x: width - margin.right,
      y: 9,
      "text-anchor": "end",
    }, "Puntos porcentuales"));

    const tip = makeTip(node);
    let taxesSeparatorDrawn = false;

    rows.forEach((item, i) => {
      const rowTop = margin.top + i * rowH;
      const center = rowTop + rowH / 2;
      const barH = compact ? 15 : 16;
      const barTop = center - barH / 2;
      const value = item.contribution;
      const endX = x(value);
      const isTax = item.key === "impuestos";

      if (isTax && !taxesSeparatorDrawn) {
        taxesSeparatorDrawn = true;
        append(svg, svgEl("line", {
          class: "bar-separator",
          x1: margin.left,
          x2: width - margin.right,
          y1: rowTop,
          y2: rowTop,
        }));
      }

      const group = svgEl("g", {
        class: "bar-row",
        tabindex: "0",
        role: "listitem",
        "aria-label": `${item.name}: contribución de ${pp(value)} al crecimiento; variación anual ${pct(item.yoy, 1, true)}; participación en el PIB ${pct(item.share)}.`,
      });

      const bg = svgEl("rect", {
        class: "bar-row-bg",
        x: margin.left - 6,
        y: rowTop + 1,
        width: plotW + margin.right + 6,
        height: rowH - 2,
        rx: 2,
      });
      bg.style.pointerEvents = "none";

      const focus = svgEl("rect", {
        class: "bar-focus",
        x: margin.left - 6,
        y: rowTop + 1,
        width: plotW + margin.right + 6,
        height: rowH - 2,
        rx: 2,
      });
      focus.style.pointerEvents = "none";

      const name = svgEl("text", {
        class: "bar-name",
        x: margin.left - 10,
        y: center + 4,
        "text-anchor": "end",
      }, SHORT_NAMES[item.key] || item.name);
      name.style.pointerEvents = "none";

      const path = roundedBarPath(zeroX, endX, barTop, barH, 3);
      const bar = path ? svgEl("path", {
        class: value >= 0 ? "bar-pos" : "bar-neg",
        d: path,
      }) : null;
      if (bar) bar.style.pointerEvents = "none";

      const labelFitsLeft = value < 0 && endX - 58 >= margin.left;
      const label = svgEl("text", {
        class: "bar-value",
        x: value >= 0 ? endX + 6 : labelFitsLeft ? endX - 6 : zeroX + 6,
        y: center + 4,
        "text-anchor": value >= 0 || !labelFitsLeft ? "start" : "end",
      }, pp(value, 2));
      label.style.pointerEvents = "none";

      const hit = svgEl("rect", {
        class: "bar-hit",
        x: margin.left - 6,
        y: rowTop,
        width: plotW + margin.right + 6,
        height: rowH,
      });
      hit.style.fill = "transparent";

      append(group, bg, focus, name, bar, label, hit);
      append(svg, group);

      const show = () => {
        removeAll(tip);
        append(tip,
          tipPeriod(item.name),
          tipValue(`${pp(value, 2)} al crecimiento`),
          tipRow("Crecimiento anual", pct(item.yoy, 1, true)),
          tipRow("Participación en el PIB", pct(item.share, 1))
        );
        placeTip(tip, node, clamp(endX, margin.left + 40, width - 60), center);
      };
      const hide = () => hideTip(tip);
      group.addEventListener("pointerenter", show);
      group.addEventListener("pointerleave", hide);
      group.addEventListener("focus", show);
      group.addEventListener("blur", hide);
    });

    node.appendChild(svg);
  }

  // ----------------------------------------------------------
  // Chart mounting / resizing
  // ----------------------------------------------------------
  function mountChart(id, renderer, minWidth = 2) {
    const node = document.getElementById(id);
    if (!node) return;
    let lastWidth = -1;
    const run = () => {
      const w = node.clientWidth;
      if (!w || w < minWidth || Math.abs(w - lastWidth) < 2) return;
      lastWidth = w;
      removeAll(node);
      renderer(node, w);
    };
    new ResizeObserver(() => requestAnimationFrame(run)).observe(node);
    run();
  }

  // ----------------------------------------------------------
  // Tables
  // ----------------------------------------------------------
  function buildTable(containerId, headers, rows) {
    const container = document.getElementById(containerId);
    if (!container) return;
    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    headers.forEach((header, i) => {
      const th = document.createElement("th");
      if (i > 0) th.className = "num";
      th.scope = "col";
      th.textContent = header;
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    const tbody = document.createElement("tbody");
    rows.forEach((row) => {
      const tr = document.createElement("tr");
      row.forEach((cell, i) => {
        const td = document.createElement("td");
        if (i > 0) td.className = "num";
        td.textContent = cell;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    append(table, thead, tbody);
    container.replaceChildren(table);
  }

  function buildChartTables() {
    buildTable(
      "growth-table",
      ["Trimestre", "Var. anual"],
      DATA.long.quarters.map((q, i) => [quarterLabel(q), pct(DATA.long.total[i], 1, true)])
    );

    buildTable(
      "composition-table",
      ["Actividad", "Participación", "Var. anual"],
      DATA.composition.map((c) => [c.name, pct(c.share, 1), pct(c.yoy, 1, true)])
    );

    buildTable(
      "sectors-table",
      ["Actividad", "Contribución", "Crecimiento anual", "Participación"],
      orderedSectors().map((s) => [
        s.name,
        pp(s.contribution, 2),
        pct(s.yoy, 1, true),
        pct(s.share, 1),
      ])
    );

  }

  function buildQuarterTable() {
    const tbody = $("#quarters-table tbody");
    if (!tbody) return;
    const n = DATA.quarters.length;
    const start = n - 8;
    for (let i = start; i < n; i += 1) {
      const tr = document.createElement("tr");
      if (i === n - 1) tr.className = "is-latest";
      const values = [
        quarterLabel(DATA.quarters[i]),
        billions(DATA.total.real[i]),
        pct(DATA.total.yoy[i], 1, true),
        pct(DATA.total.qoq[i], 1, true),
        billions(DATA.total.nominal[i]),
        pct(DATA.total.deflatorYoy[i], 1, true),
      ];
      values.forEach((value, col) => {
        const td = document.createElement("td");
        td.textContent = value;
        if (col > 0) {
          td.className = "num";
          if (col === 2 || col === 3 || col === 5) {
            const raw = [null, null, DATA.total.yoy[i], DATA.total.qoq[i], null, DATA.total.deflatorYoy[i]][col];
            if (Number.isFinite(raw)) td.classList.add(raw >= 0 ? "var-pos" : "var-neg");
          }
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    }
  }

  function setupDataToggles() {
    $$(".data-toggle").forEach((button) => {
      const target = document.getElementById(button.dataset.table);
      if (!target) return;
      button.addEventListener("click", () => {
        const opening = target.hidden;
        target.hidden = !opening;
        button.setAttribute("aria-expanded", String(opening));
        button.textContent = opening ? "Ocultar" : "Datos";
      });
    });
  }

  // ----------------------------------------------------------
  // Theme / navigation
  // ----------------------------------------------------------
  function setupTheme() {
    const button = $("#theme-toggle");
    if (!button) return;
    const text = $(".theme-toggle__text", button);
    const icon = $(".theme-toggle__icon", button);

    const apply = (theme) => {
      document.documentElement.dataset.theme = theme;
      const dark = theme === "dark";
      button.setAttribute("aria-pressed", String(dark));
      button.setAttribute("aria-label", dark ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
      if (text) text.textContent = dark ? "Claro" : "Oscuro";
      if (icon) icon.textContent = dark ? "☀" : "☾";
    };

    let theme = document.documentElement.dataset.theme === "dark" ? "dark" : "light";
    apply(theme);

    button.addEventListener("click", () => {
      theme = theme === "dark" ? "light" : "dark";
      apply(theme);
      try { localStorage.setItem("pib-theme", theme); } catch (e) { /* localStorage may be disabled */ }
    });
  }

  function setupScrollSpy() {
    const links = $$(".nav a");
    const sections = links
      .map((link) => document.getElementById(link.getAttribute("href").slice(1)))
      .filter(Boolean);
    if (!sections.length || !("IntersectionObserver" in window)) return;

    const setActive = (id) => {
      links.forEach((link) => {
        if (link.getAttribute("href") === `#${id}`) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      });
    };

    const observer = new IntersectionObserver((entries) => {
      const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio);
      if (visible.length) setActive(visible[0].target.id);
    }, { rootMargin: "-18% 0px -65% 0px", threshold: [0.05, 0.2, 0.5] });

    sections.forEach((section) => observer.observe(section));
    links.forEach((link) => {
      link.addEventListener("click", () => setActive(link.getAttribute("href").slice(1)));
    });
  }

  function setChartLabels() {
    const growth = $("#growth-chart");
    if (growth) {
      growth.setAttribute(
        "aria-label",
        `Crecimiento anual del PIB real de México de 1981 a 2026. En el ${quarterLabel(latest.quarter)} fue de ${pct(latest.yoy, 1, true)}.`
      );
    }
    const sectors = $("#sectors-chart");
    if (sectors) {
      sectors.setAttribute(
        "aria-label",
        `Contribución de cada actividad al crecimiento anual del PIB en el ${quarterLabel(latest.quarter)}. El crecimiento total fue de ${pct(latest.yoy, 1, true)}.`
      );
    }
    const segbar = $("#segbar");
    if (segbar) {
      segbar.setAttribute(
        "aria-label",
        `Composición del PIB del ${quarterLabel(latest.quarter)}: ${DATA.composition.map((c) => `${c.name}, ${pct(c.share, 1)}`).join("; ")}.`
      );
    }
    const sectorsFoot = $("#sectors-foot span");
    if (sectorsFoot) {
      sectorsFoot.textContent = `Total: ${pp(latest.contribution, 2)}. Los impuestos netos completan el PIB y no son una actividad económica.`;
    }
  }

  // ----------------------------------------------------------
  // Init
  // ----------------------------------------------------------
  function init() {
    setHeroCopy();
    setHeroFigure();
    setKpis();
    buildChartTables();
    buildQuarterTable();
    setupDataToggles();
    setupTheme();
    setupScrollSpy();
    setChartLabels();

    const yoy12 = DATA.total.yoy.slice(-12);
    mountSpark("hero-spark", yoy12);

    mountChart("growth-chart", (node, width) => renderGrowth(node, width));
    mountChart("sectors-chart", (node, width) => renderSectors(node, width));
    mountComposition();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
