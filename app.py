"""Streamlit dashboard: PIB Trimestral de México.

Run with:
    streamlit run app.py

Data source: the INEGI PIBT tabulates already transformed in data/pib-data.js
and data/pib_trimestral.csv. No external data is fetched.
"""
from __future__ import annotations

import html as html_lib
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------------------------------
# Page & paths
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="PIB Trimestral de México · Cuentas Nacionales",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

PAPER = "#fff1e5"
CARD = "#fff7ef"
INK = "#1c1917"
INK_SOFT = "#3d342e"
MUTED = "#6e6259"
MUTED_2 = "#78685b"
RULE = "#e6d4c3"
RULE_STRONG = "#cdb6a3"
GRID = "#e9d8c8"
CLARET = "#990f3d"
CLARET_INK = "#8a0d37"
TEAL = "#00908a"
TEAL_TEXT = "#006c66"
GOLD = "#a9761f"
TAX = "#c9b7a7"
NEGATIVE = "#990f3d"
POSITIVE = "#00908a"
NEGATIVE_TEXT = "#8f0e39"
FOOTER_BG = "#1c1917"
FOOTER_INK = "#fff1e5"

SERIF = 'Georgia, "Iowan Old Style", "Palatino Linotype", "Times New Roman", serif'
SANS = '"Helvetica Neue", Helvetica, Arial, "Segoe UI", sans-serif'
PLOTLY_FONT = "Helvetica Neue, Helvetica, Arial, Segoe UI, sans-serif"

SHORT_NAMES = {
    "primarias": "Actividades primarias",
    "mineria": "Minería",
    "energia": "Energía eléctrica",
    "construccion": "Construcción",
    "manufacturas": "Manufacturas",
    "comercio": "Comercio",
    "transportes": "Transportes",
    "informacion": "Información",
    "finanzas": "Servicios financieros",
    "inmobiliarios": "Inmobiliarios",
    "profesionales": "Servs. profesionales",
    "educacion_salud": "Educación y salud",
    "recreacion_turismo": "Turismo y recreación",
    "otros_gobierno": "Gobierno y otros",
    "impuestos": "Impuestos netos",
}


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_payload() -> dict:
    path = DATA_DIR / "pib-data.js"
    raw = path.read_text(encoding="utf-8")
    payload = raw.split("=", 1)[1].strip().rstrip(";")
    return json.loads(payload)


@st.cache_data(show_spinner=False)
def load_csv_bytes() -> bytes:
    return (DATA_DIR / "pib_trimestral.csv").read_bytes()


def build_frames(data: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    quarters = pd.DataFrame({
        "quarter": data["quarters"],
        "real": data["total"]["real"],
        "nominal": data["total"]["nominal"],
        "yoy": data["total"]["yoy"],
        "qoq": data["total"]["qoq"],
        "nominalYoy": data["total"]["nominalYoy"],
        "deflatorYoy": data["total"]["deflatorYoy"],
    })
    quarters["date"] = pd.PeriodIndex(quarters["quarter"], freq="Q").to_timestamp()

    long = pd.DataFrame({
        "quarter": data["long"]["quarters"],
        "yoy": data["long"]["total"],
    })
    long = long.dropna(subset=["yoy"]).reset_index(drop=True)
    long["date"] = pd.PeriodIndex(long["quarter"], freq="Q").to_timestamp()

    sectors = pd.DataFrame(data["sectors"])
    composition = pd.DataFrame(data["composition"])
    return quarters, long, sectors, composition


# --------------------------------------------------------------------------
# Formatting
# --------------------------------------------------------------------------
MINUS = "−"


def fmt_num(value: float, digits: int = 2) -> str:
    if pd.isna(value):
        return "—"
    return f"{value:,.{digits}f}"


def fmt_pct(value: float, digits: int = 1, signed: bool = False) -> str:
    if pd.isna(value):
        return "—"
    sign = MINUS if value < 0 else ("+" if signed and value > 0 else "")
    return f"{sign}{abs(value):,.{digits}f}%"


def fmt_pp(value: float, digits: int = 2, signed: bool = True) -> str:
    if pd.isna(value):
        return "—"
    sign = MINUS if value < 0 else ("+" if signed and value > 0 else "")
    return f"{sign}{abs(value):,.{digits}f} pp"


def fmt_billions(value: float) -> str:
    return f"{value / 1e6:,.2f}"


def quarter_label(quarter: str) -> str:
    year, q = quarter.split("Q")
    return f"{q}T {year}"


def qdate(quarter: str) -> pd.Timestamp:
    return pd.Period(quarter, freq="Q").to_timestamp()


def arrow(value: float) -> str:
    return "▲" if value > 0 else "▼" if value < 0 else "="


def delta_class(value: float) -> str:
    return "ft-delta-up" if value > 0 else "ft-delta-down" if value < 0 else ""


def delta_html(value: float, text: str, compare: str = "") -> str:
    suffix = f" {compare}" if compare else ""
    return f'<span class="{delta_class(value)}">{arrow(value)} {text}</span>{suffix}'


# --------------------------------------------------------------------------
# Strings / small HTML components
# --------------------------------------------------------------------------
def sparkline_svg(values: list[float], width: int = 190, height: int = 48) -> str:
    clean = [float(v) for v in values if pd.notna(v)]
    if len(clean) < 2:
        return ""
    pad = 2.5
    lo = min(clean + [0.0])
    hi = max(clean + [0.0])
    span = hi - lo or 1.0

    def x(i: int) -> float:
        return pad + i * (width - 2 * pad) / (len(values) - 1)

    def y(v: float) -> float:
        return height - pad - ((v - lo) / span) * (height - 2 * pad)

    pts = [(x(i), y(float(v))) for i, v in enumerate(values)]
    line = "M" + " L".join(f"{xx:.2f},{yy:.2f}" for xx, yy in pts)
    area = (
        f"M{pts[0][0]:.2f},{height - pad:.2f} "
        + " ".join(f"L{xx:.2f},{yy:.2f}" for xx, yy in pts)
        + f" L{pts[-1][0]:.2f},{height - pad:.2f} Z"
    )
    zero = ""
    if lo < 0 < hi:
        zy = y(0)
        zero = f'<line class="ft-spark-zero" x1="{pad}" x2="{width - pad}" y1="{zy:.2f}" y2="{zy:.2f}"/>'
    lx, ly = pts[-1]
    return f"""<svg class="ft-spark" viewBox="0 0 {width} {height}" preserveAspectRatio="none" aria-hidden="true">
      {zero}<path class="ft-spark-area" d="{area}"/><path class="ft-spark-line" d="{line}"/>
      <circle class="ft-spark-dot" cx="{lx:.2f}" cy="{ly:.2f}" r="2.7"/>
    </svg>"""


def card_head(kicker: str, title: str, subtitle: str, anchor: str | None = None) -> str:
    id_attr = f' id="{anchor}"' if anchor else ""
    return f"""<div class="ft-card-head"{id_attr}>
      <p class="ft-card-kicker">{html_lib.escape(kicker)}</p>
      <h2 class="ft-card-title">{html_lib.escape(title)}</h2>
      <p class="ft-card-sub">{html_lib.escape(subtitle)}</p>
    </div>"""


def table_html(headers: list[str], rows: list[list[str]], numeric: set[int] | None = None) -> str:
    numeric = numeric or set()
    head = "".join(
        f'<th class="{"num" if i in numeric else ""}" scope="col">{h}</th>'
        for i, h in enumerate(headers)
    )
    body = "".join(
        "<tr>"
        + "".join(
            f'<td class="{"num" if i in numeric else ""}">{cell}</td>'
            for i, cell in enumerate(row)
        )
        + "</tr>"
        for row in rows
    )
    return f'<table class="ft-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def details(summary: str, table: str) -> str:
    return f"""<details class="ft-details"><summary>{summary}</summary>
      <div class="ft-table-wrap">{table}</div>
    </details>"""


# --------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------
CSS = r"""
<style>
:root{
  --paper:#fff1e5; --card:#fff7ef; --ink:#1c1917; --ink-soft:#3d342e;
  --muted:#6e6259; --muted2:#78685b; --rule:#e6d4c3; --rule-strong:#cdb6a3;
  --grid:#e9d8c8; --claret:#990f3d; --claret-ink:#8a0d37; --teal:#00908a;
  --gold:#a9761f; --tax:#c9b7a7; --pos:#00908a; --neg:#990f3d;
  --pos-text:#006c66; --neg-text:#8f0e39; --footer-bg:#1c1917; --footer-ink:#fff1e5;
  --serif: Georgia, "Iowan Old Style", "Palatino Linotype", "Times New Roman", serif;
  --sans: "Helvetica Neue", Helvetica, Arial, "Segoe UI", sans-serif;
  --page-pad: 2rem;
  --shadow: 0 1px 0 rgba(28,25,23,.035);
}

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"]{
  background: var(--paper) !important;
  color: var(--ink);
}
html, body, [data-testid="stAppViewContainer"]{ font-family: var(--sans); }
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stAppDeployButton"], #MainMenu, footer:not(.ft-footer) { display:none !important; }
[data-testid="stAppViewContainer"] > section > div { padding-top: 0 !important; }
.block-container{
  max-width: 1240px;
  padding: .35rem var(--page-pad) 0 var(--page-pad);
}
div[data-testid="stVerticalBlock"]{ gap: 1.25rem; }
div[data-testid="stHorizontalBlock"]{ gap: 1.5rem !important; align-items: stretch !important; }
div[data-testid="stColumn"]{
  background: var(--card);
  border: 1px solid var(--rule);
  border-radius: 2px;
  padding: 1.25rem 1.35rem 1rem;
  box-shadow: var(--shadow);
  box-sizing: border-box;
}
div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"]{ gap: .5rem !important; height: 100%; }
div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] > div[data-testid="stElementContainer"]:last-child{ margin-top: auto; }
div[data-testid="stHtml"]{ margin: 0; }
div[data-testid="stPlotlyChart"]{ background: transparent !important; margin: 0 !important; padding: 0 !important; }
div[data-testid="stPlotlyChart"] > div{ background: transparent !important; }
.js-plotly-plot .plotly .main-svg{ background: transparent !important; }

a{ color: var(--claret-ink); text-underline-offset: 3px; }

/* ---------- masthead ---------- */
.ft-masthead{ border-bottom: 1px solid var(--rule-strong); background: var(--paper); }
.ft-masthead-top{ display:flex; align-items:center; justify-content:space-between; gap:24px; padding:17px 0 15px; }
.ft-brand{ display:flex; align-items:center; gap:13px; }
.ft-brand-mark{ width:4px; height:38px; background:var(--claret); flex:0 0 auto; }
.ft-brand-name{ font-family:var(--serif); font-size:21px; font-weight:700; line-height:1.1; letter-spacing:-.015em; }
.ft-brand-sub{ margin-top:3px; color:var(--muted); font-size:9.5px; letter-spacing:.11em; text-transform:uppercase; }
.ft-masthead-meta{ display:flex; align-items:center; gap:14px; }
.ft-date{ color:var(--muted); font-size:11px; white-space:nowrap; }
.ft-tag{ border:1px solid var(--rule-strong); padding:6px 9px; color:var(--muted); font-size:9px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; }
.ft-nav{ display:flex; gap:28px; overflow-x:auto; border-top:1px solid var(--rule); scrollbar-width:none; }
.ft-nav::-webkit-scrollbar{ display:none; }
.ft-nav a{ position:relative; display:block; padding:11px 0 12px; color:var(--muted); font-size:10px; font-weight:700; letter-spacing:.11em; text-transform:uppercase; text-decoration:none; white-space:nowrap; }
.ft-nav a:hover{ color:var(--claret-ink); }
.ft-nav a:first-child{ color:var(--claret-ink); }
.ft-nav a:first-child::after{ content:""; position:absolute; left:0; right:0; bottom:-1px; height:2px; background:var(--claret); }

/* ---------- hero ---------- */
.ft-hero{ display:grid; grid-template-columns:minmax(0,1.55fr) minmax(280px,.7fr); gap:3.4rem; align-items:end; padding:3.2rem 0 2.6rem; }
.ft-kicker{ color:var(--claret-ink); font-size:10px; font-weight:700; letter-spacing:.14em; text-transform:uppercase; }
.ft-hero h1{ max-width:20ch; margin:14px 0 0; font-family:var(--serif); font-size:clamp(2.15rem,4.35vw,3.55rem); font-weight:400; line-height:1.045; letter-spacing:-.025em; text-wrap:balance; }
.ft-deck{ max-width:57ch; margin:20px 0 0; color:var(--ink-soft); font-family:var(--serif); font-size:17px; line-height:1.55; }
.ft-byline{ margin:18px 0 0; padding-top:11px; border-top:1px solid var(--rule); color:var(--muted); font-size:10px; letter-spacing:.055em; text-transform:uppercase; }
.ft-hero-figure{ border-left:1px solid var(--rule); padding-left:2.1rem; padding-bottom:3px; }
.ft-hero-rule{ width:38px; height:3px; margin-bottom:14px; background:var(--claret); }
.ft-hero-label{ color:var(--ink-soft); font-size:10px; font-weight:700; letter-spacing:.11em; text-transform:uppercase; }
.ft-hero-value{ margin-top:4px; color:var(--ink); font-family:var(--sans); font-size:clamp(4.1rem,7vw,5.9rem); font-weight:600; line-height:.96; letter-spacing:-.055em; }
.ft-hero-value span{ margin-left:2px; font-size:.48em; font-weight:500; letter-spacing:-.02em; }
.ft-hero-delta{ margin-top:11px; color:var(--muted); font-size:12px; }
.ft-hero-delta .ft-delta-up, .ft-hero-delta .ft-delta-down{ font-weight:700; margin-right:3px; }
.ft-hero-caption{ margin-top:7px; color:var(--muted2); font-size:9px; letter-spacing:.05em; text-transform:uppercase; }
.ft-spark{ display:block; width:100%; height:48px; margin-top:16px; overflow:visible; }
.ft-spark-zero{ stroke:var(--grid); stroke-width:1; shape-rendering:crispEdges; }
.ft-spark-area{ fill:var(--teal); opacity:.10; }
.ft-spark-line{ fill:none; stroke:var(--teal); stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
.ft-spark-dot{ fill:var(--claret); stroke:var(--card); stroke-width:1.5; }
.ft-delta-up{ color:var(--pos-text); }
.ft-delta-down{ color:var(--neg-text); }

/* ---------- KPI band ---------- */
.ft-kpis{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); border-top:1px solid var(--rule-strong); border-bottom:1px solid var(--rule-strong); }
.ft-kpi{ min-width:0; padding:1.4rem 1.7rem 1.25rem; background:rgba(255,247,239,.55); }
.ft-kpi + .ft-kpi{ border-left:1px solid var(--rule); }
.ft-kpi-label{ color:var(--muted); font-size:9.5px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
.ft-kpi-row{ display:flex; align-items:flex-end; justify-content:space-between; gap:12px; margin-top:7px; }
.ft-kpi-value{ font-family:var(--sans); font-size:33px; font-weight:600; line-height:1; letter-spacing:-.04em; white-space:nowrap; }
.ft-kpi-unit{ margin-top:5px; color:var(--muted); font-size:11.5px; }
.ft-kpi-delta{ margin-top:8px; color:var(--muted); font-size:11.5px; }
.ft-kpi-delta .ft-delta-up, .ft-kpi-delta .ft-delta-down{ font-weight:700; margin-right:2px; }

/* ---------- cards ---------- */
.ft-card{ background:var(--card); border:1px solid var(--rule); border-radius:2px; padding:1.4rem 1.5rem 1rem; box-shadow:var(--shadow); box-sizing:border-box; }
.ft-card-head{ min-width:0; }
.ft-card-kicker{ margin:0; color:var(--claret-ink); font-size:9px; font-weight:700; letter-spacing:.13em; text-transform:uppercase; }
.ft-card-title{ margin:5px 0 0; font-family:var(--serif); font-size:21px; font-weight:700; line-height:1.16; letter-spacing:-.012em; }
.ft-card-sub{ margin:4px 0 0; color:var(--muted); font-size:11px; line-height:1.4; }
.ft-card-foot{ margin-top:.7rem; padding-top:.65rem; border-top:1px solid var(--rule); color:var(--muted2); font-size:10px; line-height:1.45; }
.ft-card-foot .ft-total{ display:block; }
.ft-legend-inline{ display:flex; align-items:center; gap:16px; margin:0 0 .25rem; color:var(--muted); font-size:10.5px; }
.ft-legend-item{ display:inline-flex; align-items:center; gap:6px; white-space:nowrap; }
.ft-legend-dot{ width:9px; height:9px; border-radius:2px; display:inline-block; }
.ft-legend-dot.pos{ background:var(--pos); }
.ft-legend-dot.neg{ background:var(--neg); }

/* Streamlit columns behave as cards */
div[data-testid="stColumn"]{ background:var(--card); border:1px solid var(--rule); border-radius:2px; padding:1.25rem 1.35rem 1rem; box-shadow:var(--shadow); box-sizing:border-box; }
div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"]{ gap:.5rem !important; }

/* ---------- details / tables ---------- */
.ft-details{ margin-top:.15rem; }
.ft-details > summary{
  display:inline-block; padding:5px 9px; border:1px solid var(--rule-strong); border-radius:2px;
  color:var(--muted); background:transparent; cursor:pointer; list-style:none;
  font-size:9px; font-weight:700; letter-spacing:.1em; text-transform:uppercase;
}
.ft-details > summary::-webkit-details-marker{ display:none; }
.ft-details > summary:hover, .ft-details[open] > summary{ color:var(--claret-ink); border-color:var(--claret); background:var(--paper); }
.ft-table-wrap{ max-height:260px; overflow:auto; margin-top:.6rem; border-top:1px solid var(--rule); }
.ft-table{ width:100%; border-collapse:collapse; font-size:11.5px; }
.ft-table th{
  position:sticky; top:0; z-index:1; padding:6px 8px; border-bottom:1px solid var(--rule-strong);
  background:var(--card); color:var(--muted); font-size:8.5px; font-weight:700; letter-spacing:.07em;
  text-transform:uppercase; text-align:left; white-space:nowrap;
}
.ft-table th.num, .ft-table td.num{ text-align:right; }
.ft-table td{ padding:6px 8px; border-bottom:1px solid var(--rule); color:var(--ink-soft); font-variant-numeric:tabular-nums; white-space:nowrap; }
.ft-table tr:last-child td{ border-bottom:0; }
.ft-var-pos{ color:var(--pos-text); font-weight:600; }
.ft-var-neg{ color:var(--neg-text); font-weight:600; }

/* ---------- composition ---------- */
.ft-segbar{ display:flex; gap:2px; width:100%; height:28px; margin:12px 0 18px; }
.ft-seg{ min-width:3px; flex-basis:0; border-radius:4px; display:flex; align-items:center; overflow:hidden; }
.ft-seg--primarias{ background:var(--gold); }
.ft-seg--secundarias{ background:var(--claret); }
.ft-seg--terciarias{ background:var(--teal); }
.ft-seg--impuestos{ background:var(--tax); }
.ft-legend{ list-style:none; margin:0; padding:0; }
.ft-legend li{ display:grid; grid-template-columns:10px minmax(0,1fr) auto; align-items:center; gap:5px 9px; padding:9px 0; border-bottom:1px solid var(--rule); }
.ft-legend li:last-child{ border-bottom:0; padding-bottom:2px; }
.ft-swatch{ width:9px; height:9px; border-radius:2px; align-self:start; margin-top:3px; }
.ft-swatch--primarias{ background:var(--gold); }
.ft-swatch--secundarias{ background:var(--claret); }
.ft-swatch--terciarias{ background:var(--teal); }
.ft-swatch--impuestos{ background:var(--tax); }
.ft-legend-name{ min-width:0; color:var(--ink-soft); font-size:11.5px; line-height:1.3; }
.ft-legend-name small{ display:block; margin-top:2px; color:var(--muted); font-size:10px; }
.ft-legend-share{ align-self:start; margin-top:1px; color:var(--ink); font-size:11.5px; font-weight:700; font-variant-numeric:tabular-nums; }
.ft-insight{ margin:16px 0 0; padding-left:11px; border-left:2px solid var(--claret); color:var(--ink-soft); font-family:var(--serif); font-size:15.5px; font-style:italic; line-height:1.4; text-wrap:pretty; }
.ft-fignote{ margin:10px 0 0; color:var(--muted2); font-size:9.5px; line-height:1.4; }

/* ---------- bottom grid ---------- */
.ft-bottom-grid{ display:grid; grid-template-columns:minmax(0,2.02fr) minmax(0,1fr); gap:24px; align-items:stretch; min-width:0; }
.ft-bottom-grid > *{ min-width:0; }
.ft-table-card{ display:flex; flex-direction:column; min-width:0; }
.ft-table-card .ft-card-head{ margin-bottom:6px; }
.ft-main-table-wrap{ overflow-x:auto; scrollbar-width:thin; }
.ft-main-table{ width:100%; border-collapse:collapse; font-size:12.5px; }
.ft-main-table th{ padding:8px 8px 7px; border-bottom:1px solid var(--rule-strong); color:var(--muted); font-size:9px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; text-align:left; white-space:nowrap; }
.ft-main-table th small{ display:block; margin-top:2px; color:var(--muted2); font-size:8.5px; font-weight:400; letter-spacing:0; text-transform:none; }
.ft-main-table th.num, .ft-main-table td.num{ text-align:right; }
.ft-main-table td{ padding:10px 8px; border-bottom:1px solid var(--rule); color:var(--ink-soft); font-variant-numeric:tabular-nums; white-space:nowrap; }
.ft-main-table td:first-child{ color:var(--ink); font-weight:600; }
.ft-main-table tr:last-child td{ border-bottom:0; }
.ft-main-table tr.ft-latest{ background:var(--paper); }
.ft-main-table tr.ft-latest td:first-child{ box-shadow:inset 3px 0 0 var(--claret); padding-left:12px; }
.ft-table-hint{ display:none; }
.ft-text-link{ color:var(--claret-ink); font-size:9.5px; font-weight:700; letter-spacing:.09em; text-transform:uppercase; text-decoration:none; border-bottom:1px solid rgba(153,15,61,.45); padding-bottom:2px; white-space:nowrap; }
.ft-text-link:hover{ border-bottom-color:var(--claret); }
.ft-table-head-row{ display:flex; align-items:flex-start; justify-content:space-between; gap:18px; }

/* ---------- ficha ---------- */
.ft-ficha{
  display:flex; flex-direction:column; padding:1.6rem 1.6rem 1.25rem;
  background:color-mix(in srgb, var(--claret) 5%, var(--card));
  border:1px solid var(--rule-strong); border-radius:2px;
}
.ft-ficha-kicker{ margin:0; color:var(--claret-ink); font-size:9px; font-weight:700; letter-spacing:.13em; text-transform:uppercase; }
.ft-ficha-title{ margin:7px 0 0; font-family:var(--serif); font-size:26px; font-weight:700; line-height:1.12; letter-spacing:-.02em; }
.ft-ficha dl{ margin:16px 0 0; }
.ft-ficha dl > div{ padding:10px 0; border-top:1px solid rgba(205,182,163,.7); }
.ft-ficha dt{ color:var(--muted); font-size:8.5px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; }
.ft-ficha dd{ margin:4px 0 0; color:var(--ink-soft); font-size:11.5px; line-height:1.5; }
.ft-button{
  display:flex; align-items:center; justify-content:space-between; gap:14px;
  margin-top:18px; padding:11px 13px; background:var(--claret); color:#fff1e5 !important;
  border:1px solid transparent; border-radius:2px; font-size:11px; font-weight:700;
  letter-spacing:.03em; text-decoration:none !important;
}
.ft-button:hover{ filter:brightness(1.08); }
.ft-button span{ font-size:15px; line-height:1; }
.ft-stamp{ margin:11px 0 0; color:var(--muted2); font-size:9px; letter-spacing:.06em; text-transform:uppercase; }

/* ---------- footer ---------- */
.ft-footer{
  margin:2.4rem calc(-1 * var(--page-pad)) 0; padding:2.2rem var(--page-pad) 1rem;
  background:var(--footer-bg); color:color-mix(in srgb, var(--footer-ink) 78%, transparent);
  font-size:11.5px; line-height:1.6;
}
.ft-footer-grid{ display:grid; grid-template-columns:1.4fr 1fr 1fr; gap:40px; padding-bottom:28px; }
.ft-footer .ft-footer-title{ margin:0 0 7px; color:var(--footer-ink); font-family:var(--serif); font-size:20px; font-weight:700; }
.ft-footer .ft-footer-label{ margin:0 0 7px; color:color-mix(in srgb, var(--footer-ink) 55%, transparent); font-size:9px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
.ft-footer p{ margin:0; color:inherit; }
.ft-footer a{ color:var(--footer-ink); text-decoration:none; }
.ft-footer-bottom{ display:flex; justify-content:space-between; gap:24px; padding:13px 0 15px; border-top:1px solid color-mix(in srgb, var(--footer-ink) 18%, transparent); color:color-mix(in srgb, var(--footer-ink) 55%, transparent); font-size:9.5px; }

.ft-sr{ position:absolute !important; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; border:0; }

/* ---------- responsive ---------- */
@media (max-width:1080px){
  .ft-bottom-grid{ grid-template-columns:minmax(0,1fr); }
  div[data-testid="stHorizontalBlock"]{ flex-direction:column !important; gap:1.25rem !important; }
  div[data-testid="stColumn"]{ width:100% !important; flex:1 1 auto !important; }
}
@media (max-width:860px){
  .ft-hero{ grid-template-columns:1fr; gap:2rem; align-items:start; padding:2.4rem 0 2rem; }
  .ft-hero h1{ max-width:24ch; }
  .ft-hero-figure{ border-left:0; border-top:1px solid var(--rule); padding-left:0; padding-top:1.4rem; }
  .ft-kpis{ grid-template-columns:1fr; }
  .ft-kpi + .ft-kpi{ border-left:0; border-top:1px solid var(--rule); }
  .ft-footer-grid{ grid-template-columns:1fr; gap:22px; }
  .ft-footer-bottom{ flex-direction:column; gap:6px; }
}
@media (max-width:620px){
  :root{ --page-pad:1rem; }
  .ft-masthead-top{ padding:13px 0; }
  .ft-brand-name{ font-size:18px; }
  .ft-brand-sub{ font-size:8.5px; letter-spacing:.07em; }
  .ft-date{ display:none; }
  .ft-tag{ font-size:8px; }
  .ft-nav{ gap:22px; }
  .ft-nav a{ font-size:9px; }
  .ft-hero{ padding:2rem 0 1.75rem; }
  .ft-hero h1{ font-size:clamp(1.95rem,9vw,2.5rem); }
  .ft-deck{ font-size:16px; }
  .ft-kpi{ padding:1.1rem 1rem; }
  .ft-kpi-value{ font-size:29px; }
  div[data-testid="stColumn"]{ padding:1rem .95rem .8rem; }
  .ft-card{ padding:1rem .95rem .8rem; }
  .ft-card-title{ font-size:19px; }
  .ft-card-sub{ font-size:10.5px; }
  .ft-table-hint{ display:block; margin-top:5px; color:var(--claret-ink); }
  .ft-table-head-row{ flex-direction:column; gap:8px; }
  .ft-footer{ margin-top:1.8rem; padding-top:1.8rem; }
  .ft-ficha{ padding:1.25rem 1rem 1rem; }
  .ft-ficha-title{ font-size:23px; }
}
</style>
"""


# --------------------------------------------------------------------------
# HTML sections
# --------------------------------------------------------------------------
def masthead_html(data: dict) -> str:
    date = data["meta"]["updatedLabel"]
    return f"""
    <header class="ft-masthead">
      <div class="ft-masthead-top">
        <div class="ft-brand">
          <span class="ft-brand-mark"></span>
          <div>
            <div class="ft-brand-name">Cuentas Nacionales</div>
            <div class="ft-brand-sub">México · Producto Interno Bruto Trimestral</div>
          </div>
        </div>
        <div class="ft-masthead-meta">
          <span class="ft-date">Actualizado el {html_lib.escape(date)}</span>
          <span class="ft-tag">Datos INEGI</span>
        </div>
      </div>
      <nav class="ft-nav">
        <a href="#panorama">Panorama</a>
        <a href="#actividades">Actividades</a>
        <a href="#tabulado">Tabulado</a>
        <a href="#ficha">Ficha del dato</a>
      </nav>
    </header>"""


def hero_html(data: dict, quarters: pd.DataFrame, composition: pd.DataFrame) -> str:
    latest = data["latest"]
    comp = composition.set_index("key")
    yoy = float(latest["yoy"])
    prev = float(latest["prevYoy"])
    services = float(comp.loc["terciarias", "yoy"])
    industry = float(comp.loc["secundarias", "yoy"])
    primary = float(comp.loc["primarias", "yoy"])

    if yoy >= 0:
        verb = "acelera a" if yoy >= prev else "avanza"
        headline = f"El PIB mexicano {verb} {fmt_pct(yoy)} anual en el tercer trimestre"
    else:
        headline = f"El PIB mexicano cae {fmt_pct(abs(yoy))} anual en el tercer trimestre"

    best = "Su mejor registro de la serie."
    for _, row in quarters.iloc[:-1].iloc[::-1].iterrows():
        if pd.notna(row["yoy"]) and row["yoy"] > yoy:
            best = f"Su mejor registro desde el {quarter_label(row['quarter'])}."
            break

    def growth_sentence(name: str, value: float, up: str, down: str) -> str:
        return f"{name} {up if value >= 0 else down} {fmt_pct(abs(value))}"

    services_txt = growth_sentence("Los servicios", services, "crecieron", "cayeron")
    industry_txt = growth_sentence("la industria", industry, "creció", "cayó")
    primary_txt = growth_sentence("las actividades primarias", primary, "avanzaron", "retrocedieron")
    ytd = float(latest["ytd"])
    ytd_txt = "acumula un alza de" if ytd >= 0 else "acumula una caída de"
    deck = (
        f"{best} {services_txt} y {industry_txt}; {primary_txt}. "
        f"En lo que va de 2026, la economía {ytd_txt} {fmt_pct(abs(ytd))}."
    )

    diff = yoy - prev
    spark = sparkline_svg(quarters["yoy"].tail(12).tolist())
    delta = f'<span class="{delta_class(diff)}">{arrow(diff)} {fmt_pp(diff, 1)}</span> frente al {quarter_label(quarters.iloc[-2]["quarter"])}'

    return f"""
    <section class="ft-hero" id="panorama">
      <div class="ft-hero-copy">
        <p class="ft-kicker">Producto Interno Bruto · Tercer trimestre de 2026</p>
        <h1>{headline}</h1>
        <p class="ft-deck">{deck}</p>
        <p class="ft-byline">Datos: INEGI · Cifras preliminares del 3T 2026</p>
      </div>
      <aside class="ft-hero-figure">
        <div class="ft-hero-rule"></div>
        <p class="ft-hero-label">Crecimiento anual del PIB real</p>
        <p class="ft-hero-value">{fmt_pct(yoy).replace('%','')}<span>%</span></p>
        <p class="ft-hero-delta">{delta}</p>
        {spark}
        <p class="ft-hero-caption">Últimos 12 trimestres · variación anual</p>
      </aside>
    </section>"""


def kpis_html(data: dict, quarters: pd.DataFrame) -> str:
    latest = data["latest"]
    real = fmt_billions(latest["real"])
    nominal = fmt_billions(latest["nominal"])
    ytd = float(latest["ytd"])
    ytd_diff = ytd - float(latest["ytdPrevious"])
    yoy = float(latest["yoy"])
    nominal_yoy = float(latest["nominalYoy"])
    prev_q = quarter_label(quarters.iloc[-5]["quarter"])
    last_q = quarter_label(quarters.iloc[-2]["quarter"])

    return f"""
    <section class="ft-kpis">
      <article class="ft-kpi">
        <p class="ft-kpi-label">PIB real anualizado</p>
        <div class="ft-kpi-row"><p class="ft-kpi-value">{real}</p></div>
        <p class="ft-kpi-unit">billones de pesos de 2018</p>
        <p class="ft-kpi-delta">{delta_html(yoy, fmt_pct(yoy, 1, True), f"vs {prev_q}")}</p>
      </article>
      <article class="ft-kpi">
        <p class="ft-kpi-label">Acumulado enero–septiembre</p>
        <div class="ft-kpi-row"><p class="ft-kpi-value">{fmt_pct(ytd, 1, True)}</p></div>
        <p class="ft-kpi-unit">variación anual del PIB real</p>
        <p class="ft-kpi-delta">{delta_html(ytd_diff, fmt_pp(ytd_diff, 1), "vs el mismo periodo de 2025")}</p>
      </article>
      <article class="ft-kpi">
        <p class="ft-kpi-label">PIB nominal anualizado</p>
        <div class="ft-kpi-row"><p class="ft-kpi-value">{nominal}</p></div>
        <p class="ft-kpi-unit">billones de pesos corrientes</p>
        <p class="ft-kpi-delta">{delta_html(nominal_yoy, fmt_pct(nominal_yoy, 1, True), f"vs {prev_q}")}</p>
      </article>
    </section>"""


def composition_fragment(composition: pd.DataFrame) -> str:
    segments = "".join(
        f'<span class="ft-seg ft-seg--{row.key}" style="flex-grow:{row.share}" '
        f'title="{html_lib.escape(row["name"])}: {fmt_pct(row.share)} del PIB"></span>'
        for _, row in composition.iterrows()
    )
    items = "".join(
        f"""<li>
          <span class="ft-swatch ft-swatch--{row.key}" aria-hidden="true"></span>
          <span class="ft-legend-name">{html_lib.escape(row["name"])}<small>{fmt_pct(row.yoy, 1, True)} anual</small></span>
          <span class="ft-legend-share">{fmt_pct(row.share)}</span>
        </li>"""
        for _, row in composition.iterrows()
    )
    services = composition.set_index("key").loc["terciarias"]
    return f"""
    <div class="ft-segbar" role="img" aria-label="Composición porcentual del PIB por actividad">{segments}</div>
    <ul class="ft-legend">{items}</ul>
    <p class="ft-insight">Los servicios concentran {fmt_pct(services.share)} del PIB y crecen {fmt_pct(abs(services.yoy))} anual.</p>
    <p class="ft-fignote">Los impuestos netos completan el PIB. Participaciones exactas en «Datos».</p>"""


def growth_details(long: pd.DataFrame) -> str:
    rows = [[quarter_label(q), fmt_pct(v, 1, True)] for q, v in zip(long["quarter"], long["yoy"])]
    return details("Datos", table_html(["Trimestre", "Var. anual"], rows, {1}))


def composition_details(composition: pd.DataFrame) -> str:
    rows = [[row["name"], fmt_pct(row.share), fmt_pct(row.yoy, 1, True)] for _, row in composition.iterrows()]
    return details("Datos", table_html(["Actividad", "Participación", "Var. anual"], rows, {1, 2}))


def sectors_details(ordered: pd.DataFrame) -> str:
    rows = [[row["name"], fmt_pp(row.contribution), fmt_pct(row.yoy, 1, True), fmt_pct(row.share)]
            for _, row in ordered.iterrows()]
    return details("Datos", table_html(["Actividad", "Contribución", "Crecimiento anual", "Participación"], rows, {1, 2, 3}))


def main_table_html(quarters: pd.DataFrame) -> str:
    last = quarters.tail(8)
    rows = []
    for i, (_, row) in enumerate(last.iterrows()):
        is_latest = i == len(last) - 1
        yoy_cls = "ft-var-pos" if row["yoy"] >= 0 else "ft-var-neg"
        qoq_cls = "ft-var-pos" if row["qoq"] >= 0 else "ft-var-neg"
        defl_cls = "ft-var-pos" if row["deflatorYoy"] >= 0 else "ft-var-neg"
        rows.append(
            f'<tr class="{"ft-latest" if is_latest else ""}">'
            f'<td>{quarter_label(row["quarter"])}</td>'
            f'<td class="num">{fmt_billions(row["real"])}</td>'
            f'<td class="num {yoy_cls}">{fmt_pct(row["yoy"], 1, True)}</td>'
            f'<td class="num {qoq_cls}">{fmt_pct(row["qoq"], 1, True)}</td>'
            f'<td class="num">{fmt_billions(row["nominal"])}</td>'
            f'<td class="num {defl_cls}">{fmt_pct(row["deflatorYoy"], 1, True)}</td>'
            "</tr>"
        )
    return f"""
    <div class="ft-main-table-wrap">
      <table class="ft-main-table">
        <thead><tr>
          <th scope="col">Trimestre</th>
          <th class="num" scope="col">PIB real<small>billones de $ de 2018</small></th>
          <th class="num" scope="col">Var. anual</th>
          <th class="num" scope="col">Var. trimestral</th>
          <th class="num" scope="col">PIB nominal<small>billones de $ corrientes</small></th>
          <th class="num" scope="col">Deflactor<small>var. anual</small></th>
        </tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>"""


def ficha_html(csv_href: str) -> str:
    return f"""
    <aside class="ft-ficha" id="ficha">
      <p class="ft-ficha-kicker">Ficha del dato</p>
      <h2 class="ft-ficha-title">Cómo leer este tablero</h2>
      <dl>
        <div><dt>Fuente</dt><dd>Archivo <em>tabulados_PIBT</em> del INEGI: Sistema de Cuentas Nacionales de México, Producto Interno Bruto Trimestral, año base 2018. Sin fuentes externas.</dd></div>
        <div><dt>Último dato</dt><dd>3T 2026, cifras preliminares. Actualización del 23 de noviembre de 2026.</dd></div>
        <div><dt>Unidad</dt><dd>Millones de pesos anualizados. Un billón equivale a un millón de millones.</dd></div>
        <div><dt>Nota</dt><dd>Las series son originales. Las variaciones trimestrales no están ajustadas por estacionalidad; las anuales sí permiten comparar el pulso económico.</dd></div>
      </dl>
      <a class="ft-button" href="{csv_href}" download="pib_trimestral.csv">Descargar el tabulado completo <span aria-hidden="true">↓</span></a>
      <p class="ft-stamp">Corte editorial: 9 de diciembre de 2026</p>
    </aside>"""


def footer_html() -> str:
    return """
    <footer class="ft-footer">
      <div class="ft-footer-grid">
        <div>
          <p class="ft-footer-title">Cuentas Nacionales</p>
          <p>Un tablero editorial sobre el Producto Interno Bruto trimestral de México, construido únicamente con el archivo <em>tabulados_PIBT</em> del INEGI.</p>
        </div>
        <div>
          <p class="ft-footer-label">Diseño</p>
          <p>Inspirado en la prensa financiera: papel cálido, tipografía con serifas, reglas finas y el dato como protagonista.</p>
        </div>
        <div>
          <p class="ft-footer-label">Datos</p>
          <p>INEGI · PIB Trimestral, año base 2018.<br>Actualización: 23 de noviembre de 2026.</p>
        </div>
      </div>
      <div class="ft-footer-bottom">
        <p>Elaborado con datos públicos. Las cifras preliminares pueden ser revisadas por el INEGI.</p>
        <a href="#panorama">Volver arriba ↑</a>
      </div>
    </footer>"""


# --------------------------------------------------------------------------
# Plotly figures
# --------------------------------------------------------------------------
def growth_figure(long: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=long["date"], y=long["yoy"], mode="lines",
        line=dict(color=TEAL, width=2, shape="linear"),
        customdata=long[["quarter"]],
        hovertemplate="<span style='font-size:9px;letter-spacing:1px'>%{customdata[0]}</span><br><b>%{y:+.1f}%</b><extra></extra>",
        name="PIB real",
    ))

    bands = [("1994Q4", "1995Q4", "1995"), ("2008Q4", "2009Q4", "2009"), ("2020Q2", "2020Q4", "2020")]
    for start, end, label in bands:
        x0, x1 = qdate(start), qdate(end)
        fig.add_vrect(x0=x0, x1=x1, fillcolor="rgba(153,15,61,.055)", line_width=0, layer="below")
        fig.add_annotation(
            x=x0 + (x1 - x0) / 2, y=1.0, xref="x", yref="paper",
            text=label, showarrow=False, yanchor="top",
            font=dict(size=9, color=MUTED_2, family=PLOTLY_FONT),
        )

    last = long.iloc[-1]
    fig.add_trace(go.Scatter(
        x=[last["date"]], y=[last["yoy"]], mode="markers",
        marker=dict(size=9, color=TEAL, line=dict(color=CARD, width=2)),
        hoverinfo="skip", showlegend=False,
    ))
    fig.add_annotation(
        x=last["date"], y=last["yoy"], xref="x", yref="y",
        text=f"<b>{fmt_pct(last['yoy'], 1, True)}</b><br><span style='font-size:9px'>{quarter_label(last['quarter'])}</span>",
        showarrow=False, xanchor="right", yanchor="bottom", xshift=-9, yshift=8,
        align="right", font=dict(size=14, color=INK, family=PLOTLY_FONT),
        bgcolor="rgba(255,247,239,.86)", borderpad=2,
    )

    tick_years = [1985, 1995, 2005, 2015, 2025]
    fig.update_xaxes(
        tickmode="array",
        tickvals=[pd.Timestamp(f"{y}-01-01") for y in tick_years],
        ticktext=[str(y) for y in tick_years],
        showgrid=False, showline=False, ticks="", tickfont=dict(size=10, color=MUTED, family=PLOTLY_FONT),
        range=[pd.Timestamp("1981-01-01"), pd.Timestamp("2026-12-31")],
        fixedrange=True,
        showspikes=True, spikemode="across", spikesnap="cursor",
        spikecolor="rgba(28,25,23,.30)", spikethickness=1, spikedash="solid",
    )
    fig.update_yaxes(
        range=[-25, 25], tickvals=[-20, -10, 0, 10, 20],
        ticktext=[f"{MINUS}{abs(v)}" if v < 0 else str(v) for v in [-20, -10, 0, 10, 20]],
        gridcolor=GRID, gridwidth=1, griddash="solid", zeroline=True,
        zerolinecolor=RULE_STRONG, zerolinewidth=1.2, showline=False,
        tickfont=dict(size=10, color=MUTED, family=PLOTLY_FONT), fixedrange=True,
    )
    fig.add_annotation(
        x=0, y=1.045, xref="paper", yref="paper", text="VARIACIÓN ANUAL, %",
        showarrow=False, xanchor="left", yanchor="bottom",
        font=dict(size=8.5, color=MUTED_2, family=PLOTLY_FONT),
    )
    fig.update_layout(
        height=360, margin=dict(l=46, r=18, t=36, b=28),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=PLOTLY_FONT, size=11, color=MUTED),
        hovermode="x", showlegend=False,
        hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(color=PAPER, family=PLOTLY_FONT, size=11)),
    )
    return fig


def ordered_sectors(sectors: pd.DataFrame) -> pd.DataFrame:
    acts = sectors[sectors["key"] != "impuestos"].sort_values("contribution", ascending=False)
    tax = sectors[sectors["key"] == "impuestos"]
    return pd.concat([acts, tax], ignore_index=True)


def sectors_figure(sectors: pd.DataFrame) -> go.Figure:
    ordered = ordered_sectors(sectors)
    names = [SHORT_NAMES.get(k, n) for k, n in zip(ordered["key"], ordered["name"])]
    values = ordered["contribution"].astype(float).tolist()
    colors = [POSITIVE if v >= 0 else NEGATIVE for v in values]
    custom = [
        [row["name"], fmt_pct(row.yoy, 1, True), fmt_pct(row.share)]
        for _, row in ordered.iterrows()
    ]

    fig = go.Figure(go.Bar(
        x=values, y=names, orientation="h",
        marker=dict(color=colors, cornerradius=4, line=dict(width=0)),
        width=0.55,
        customdata=custom,
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            "Contribución: %{x:+.2f} pp<br>"
            "Crecimiento anual: %{customdata[1]}<br>"
            "Participación en el PIB: %{customdata[2]}<extra></extra>"
        ),
        showlegend=False,
    ))

    for name, value in zip(names, values):
        fig.add_annotation(
            x=(value + 0.02) if value >= 0 else 0.015,
            y=name, xref="x", yref="y",
            text=fmt_pp(value),
            showarrow=False, xanchor="left",
            font=dict(size=10.5, color=INK, family=PLOTLY_FONT),
        )

    # Separate the taxes row from the economic activities.
    if (ordered["key"] == "impuestos").any():
        tax_y = len(ordered) - 1
        fig.add_shape(
            type="line", xref="paper", x0=0, x1=1,
            yref="y", y0=tax_y - 0.5, y1=tax_y - 0.5,
            line=dict(color=RULE_STRONG, width=1), layer="below",
        )

    xmax = max(1.7, max(values) + 0.24)
    step = 0.5
    tickvals = []
    v = 0
    while v <= xmax:
        tickvals.append(round(v, 2))
        v += step
    fig.update_xaxes(
        range=[-0.08, xmax], tickvals=tickvals,
        tickfont=dict(size=10, color=MUTED, family=PLOTLY_FONT),
        gridcolor=GRID, gridwidth=1, griddash="solid",
        zeroline=True, zerolinecolor=RULE_STRONG, zerolinewidth=1.2,
        showline=False, fixedrange=True,
    )
    fig.update_yaxes(
        autorange="reversed", showgrid=False, showline=False, ticks="", ticklen=0,
        tickfont=dict(size=11, color=INK_SOFT, family=PLOTLY_FONT), fixedrange=True,
        automargin=True,
    )
    fig.add_annotation(
        x=1, y=1.035, xref="paper", yref="paper", text="PUNTOS PORCENTUALES",
        showarrow=False, xanchor="right", yanchor="bottom",
        font=dict(size=8.5, color=MUTED_2, family=PLOTLY_FONT),
    )
    fig.update_layout(
        height=500, margin=dict(l=12, r=38, t=30, b=30),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=PLOTLY_FONT, size=11, color=MUTED),
        bargap=0.35, showlegend=False,
        hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(color=PAPER, family=PLOTLY_FONT, size=11)),
    )
    return fig


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    st.html(CSS)
    try:
        data = load_payload()
        quarters, long, sectors, composition = build_frames(data)
        csv_bytes = load_csv_bytes()
    except Exception as exc:  # pragma: no cover - clear setup error
        st.error(f"No se pudieron cargar los datos del tablero: {exc}")
        st.stop()
        return

    # Streamlit serves files from ./static when enableStaticServing is on;
    # keep the downloadable tabulate there, sourced from the existing CSV.
    STATIC_DIR.mkdir(exist_ok=True)
    static_csv = STATIC_DIR / "pib_trimestral.csv"
    if not static_csv.exists() or static_csv.read_bytes() != csv_bytes:
        static_csv.write_bytes(csv_bytes)
    csv_href = "app/static/pib_trimestral.csv"

    latest = data["latest"]

    st.html(masthead_html(data))
    st.html(hero_html(data, quarters, composition))
    st.html(kpis_html(data, quarters))

    # Main row: growth chart + composition
    main_col, side_col = st.columns([2.02, 1], gap="large")
    with main_col:
        st.html(card_head(
            "Serie histórica",
            "Crecimiento anual del PIB real",
            "Variación porcentual anual, 1981–2026",
        ))
        st.plotly_chart(
            growth_figure(long),
            width="stretch",
            theme=None,
            config={"displayModeBar": False, "responsive": True},
            alt="Gráfica de líneas del crecimiento anual del PIB real de México, 1981 a 2026.",
        )
        st.html(growth_details(long))
        st.html('<p class="ft-card-foot">Las bandas sombreadas marcan las recesiones de 1995, 2009 y 2020.</p>')

    with side_col:
        st.html(card_head(
            "Estructura",
            "De qué está hecho el PIB",
            "Participación por actividad, 3T 2026",
        ))
        st.html(composition_fragment(composition))
        st.html(composition_details(composition))
        st.html('<p class="ft-card-foot">Calculada con valores corrientes; las participaciones también reflejan los precios.</p>')

    # Sector contributions, full-width card
    sector_col = st.columns([1], gap="large")[0]
    with sector_col:
        st.html(card_head(
            "Motores del trimestre",
            "Quién empujó el crecimiento",
            "Contribución al crecimiento anual, puntos porcentuales · 3T 2026",
            anchor="actividades",
        ))
        st.html('<div class="ft-legend-inline"><span class="ft-legend-item"><span class="ft-legend-dot pos"></span>Sumó</span><span class="ft-legend-item"><span class="ft-legend-dot neg"></span>Restó</span></div>')
        st.plotly_chart(
            sectors_figure(sectors),
            width="stretch",
            theme=None,
            config={"displayModeBar": False, "responsive": True},
            alt="Gráfica de barras horizontales con la contribución de cada actividad al crecimiento del PIB en el tercer trimestre de 2026.",
        )
        st.html(sectors_details(ordered_sectors(sectors)))
        st.html(f'<p class="ft-card-foot">Total: {fmt_pp(latest["contribution"])}. Los impuestos netos completan el PIB y no son una actividad económica.</p>')

    # Table + methodological note
    st.html(f"""
    <section class="ft-bottom-grid" aria-label="Tabulado trimestral y ficha metodológica">
      <article class="ft-card ft-table-card" id="tabulado">
        <div class="ft-table-head-row">
          <div>
            <p class="ft-card-kicker">Tabulado</p>
            <h2 class="ft-card-title">Los últimos ocho trimestres</h2>
            <p class="ft-card-sub">Niveles anualizados, variaciones y deflactor</p>
          </div>
          <a class="ft-text-link" href="{csv_href}" download="pib_trimestral.csv">Descargar CSV ↓</a>
        </div>
        {main_table_html(quarters)}
        <p class="ft-card-foot">La variación trimestral se calcula sobre la serie original y no está ajustada por estacionalidad.<span class="ft-table-hint">Desliza la tabla para ver todas las columnas →</span></p>
      </article>
      {ficha_html(csv_href)}
    </section>""")

    st.html(footer_html())


if __name__ == "__main__":
    main()
