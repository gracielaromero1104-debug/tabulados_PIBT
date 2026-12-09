"""Build the dashboard dataset from INEGI's PIBT tabulados.

Inputs (in ../data/inegi):
  PIBT_2.xlsx   Series originales, millones de pesos anualizados a precios de 2018
                (niveles, variación anual, estructura y contribución en 4 bloques)
  PIBT_3.xlsx   Series originales, millones de pesos anualizados corrientes
  PIBT_r_3.xlsx Valores constantes, variación porcentual anual (serie larga 1980-2026)

Outputs (in ../data):
  pib-data.js       window.PIB_DATA = {...}
  pib_trimestral.csv
"""
import csv
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

BASE_DIR = Path(__file__).resolve().parent.parent
RAW = BASE_DIR / "data" / "inegi"
OUT = BASE_DIR / "data"
FY = 1993          # first year in PIBT_2/3
LV = 8             # first data row of the levels block
BLOCK = 185        # rows between equivalent concepts in consecutive blocks
QCOLS = 7          # T1..T4 + 6 Meses + 9 Meses + Anual

sys.stdout.reconfigure(encoding="utf-8")


def num(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    if text in {"", "NA", "N/A", "-", "--"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def qcol(year, q, first_year=FY):
    """1-based column index for T{q} of {year}. Column 1 is the concept label."""
    return 2 + QCOLS * (year - first_year) + (q - 1)


def cell(rows, row, column):
    if row < 1 or row > len(rows):
        return None
    line = rows[row - 1]
    if column < 1 or column > len(line):
        return None
    return line[column - 1]


def row_series(rows, row, quarters, first_year=FY):
    return [num(cell(rows, row, qcol(y, q, first_year))) for y, q in quarters]


def pct_change(new, old):
    if new is None or old in (None, 0):
        return None
    return (new / old - 1) * 100


def load_rows(workbook, sheet="Tabulado"):
    ws = workbook[sheet]
    return [list(r) for r in ws.iter_rows(values_only=True)]


def main():
    quarters = [(y, q) for y in range(FY, 2027) for q in (1, 2, 3, 4)]
    quarters = [p for p in quarters if p <= (2026, 3)]
    qlabels = [f"{y}Q{q}" for y, q in quarters]
    n = len(quarters)

    wb2 = load_workbook(RAW / "PIBT_2.xlsx", read_only=True, data_only=True)
    wb3 = load_workbook(RAW / "PIBT_3.xlsx", read_only=True, data_only=True)
    wbr = load_workbook(RAW / "PIBT_r_3.xlsx", read_only=True, data_only=True)
    rows2 = load_rows(wb2)
    rows3 = load_rows(wb3)
    rowsr = load_rows(wbr)

    # --- headline series -------------------------------------------------
    real = row_series(rows2, LV, quarters)                       # annualised, 2018 prices
    nominal = row_series(rows3, LV, quarters)                    # annualised, current prices
    yoy = row_series(rows2, LV + BLOCK, quarters)                # official annual % change
    contribution = row_series(rows2, LV + 3 * BLOCK, quarters)   # contribution, pp
    ytd_2026 = num(cell(rows2, LV + BLOCK, qcol(2026, 1) + 5))   # 9 Meses column
    ytd_2025 = num(cell(rows2, LV + BLOCK, qcol(2025, 1) + 5))

    def derived(series):
        return [pct_change(v, series[i - 4]) if i >= 4 else None for i, v in enumerate(series)]

    qoq = [pct_change(real[i], real[i - 1]) if i >= 1 else None for i in range(n)]
    deflator = [(nominal[i] / real[i] * 100) if real[i] else None for i in range(n)]
    deflator_yoy = derived(deflator)
    nominal_yoy = derived(nominal)

    # --- long annual-variation series from PIBT_r_3 (1981-2026) ----------
    long_quarters = [(y, q) for y in range(1980, 2027) for q in (1, 2, 3, 4)]
    long_quarters = [p for p in long_quarters if (1981, 1) <= p <= (2026, 3)]
    long_labels = [f"{y}Q{q}" for y, q in long_quarters]
    long_total = row_series(rowsr, 7, long_quarters, 1980)   # PIB
    long_prim = row_series(rowsr, 10, long_quarters, 1980)  # primarias
    long_sec = row_series(rowsr, 11, long_quarters, 1980)   # secundarias
    long_ter = row_series(rowsr, 12, long_quarters, 1980)   # terciarias

    # --- sector groups ----------------------------------------------------
    sector_defs = [
        ("primarias", "Actividades primarias", [11]),
        ("mineria", "Minería", [19]),
        ("energia", "Energía eléctrica", [23]),
        ("construccion", "Construcción", [25]),
        ("manufacturas", "Manufacturas", [29]),
        ("comercio", "Comercio", [138, 139]),
        ("transportes", "Transportes", [140]),
        ("informacion", "Información y medios", [152]),
        ("finanzas", "Servicios financieros", [159]),
        ("inmobiliarios", "Servicios inmobiliarios", [164]),
        ("profesionales", "Servs. profesionales y corporativos", [168, 169, 170]),
        ("educacion_salud", "Educación y salud", [173, 174]),
        ("recreacion_turismo", "Recreación y turismo", [179, 183]),
        ("otros_gobierno", "Gobierno y otros servicios", [186, 191]),
    ]
    tax_row = 9

    def aggregate_series(block, rows):
        out = []
        for (y, q) in quarters:
            column = qcol(y, q)
            total = 0.0
            seen = False
            for r in rows:
                v = num(cell(rows2, r + block * BLOCK, column))
                if v is not None:
                    total += v
                    seen = True
            out.append(total if seen else None)
        return out

    sectors = []
    for key, name, rows in sector_defs:
        lv = aggregate_series(0, rows)
        yy = aggregate_series(1, rows)
        sh = aggregate_series(2, rows)
        ct = aggregate_series(3, rows)
        latest_share = sh[-1]
        latest_level = lv[-1]
        latest_yoy = pct_change(latest_level, lv[-5]) if lv[-5] else None
        if key == "primarias" and yy[-1] is not None:
            latest_yoy = yy[-1]  # official figure
        sectors.append({
            "key": key,
            "name": name,
            "contribution": round(ct[-1], 4) if ct[-1] is not None else None,
            "yoy": round(latest_yoy, 4) if latest_yoy is not None else None,
            "share": round(latest_share, 4) if latest_share is not None else None,
            "level": round(latest_level, 3) if latest_level is not None else None,
        })

    taxes = {
        "key": "impuestos",
        "name": "Impuestos netos",
        "contribution": round(num(cell(rows2, tax_row + 3 * BLOCK, qcol(2026, 3))), 4),
        "yoy": round(num(cell(rows2, tax_row + 1 * BLOCK, qcol(2026, 3))), 4),
        "share": round(num(cell(rows2, tax_row + 2 * BLOCK, qcol(2026, 3))), 4),
        "level": round(num(cell(rows2, tax_row, qcol(2026, 3))), 3),
    }

    # --- composition (official structure block, latest quarter) ----------
    comp_rows = [("primarias", "Actividades primarias", 11),
                 ("secundarias", "Actividades secundarias", 18),
                 ("terciarias", "Actividades terciarias", 137),
                 ("impuestos", "Impuestos netos", 9)]
    composition = []
    for key, name, r in comp_rows:
        composition.append({
            "key": key,
            "name": name,
            "share": round(num(cell(rows2, r + 2 * BLOCK, qcol(2026, 3))), 4),
            "yoy": round(num(cell(rows2, r + 1 * BLOCK, qcol(2026, 3))), 4),
        })

    # --- latest-quarter checks -------------------------------------------
    latest = {
        "quarter": qlabels[-1],
        "label": "3T 2026",
        "real": round(real[-1], 3),
        "nominal": round(nominal[-1], 3),
        "yoy": round(yoy[-1], 4),
        "qoq": round(qoq[-1], 4),
        "nominalYoy": round(nominal_yoy[-1], 4),
        "deflatorYoy": round(deflator_yoy[-1], 4),
        "ytd": round(ytd_2026, 4),
        "ytdPrevious": round(ytd_2025, 4),
        "prevYoy": round(yoy[-2], 4),
        "contribution": round(contribution[-1], 4),
    }

    sum_contrib = sum(s["contribution"] for s in sectors if s["contribution"] is not None) + (taxes["contribution"] or 0)
    print(f"Latest: {latest}")
    print(f"Sum of grouped contributions: {sum_contrib:.4f} vs total {latest['contribution']:.4f}")
    print(f"Sum of shares: {sum(c['share'] for c in composition):.4f}")
    print("Sectors:")
    for s in sorted(sectors + [taxes], key=lambda x: -(x["contribution"] or 0)):
        print(f"  {s['name']:<38} contrib {s['contribution']:+.3f} pp  yoy {s['yoy']:+.2f}%  share {s['share']:.2f}%")
    print(f"Long series: {len(long_labels)} quarters, first {long_labels[0]}, last {long_labels[-1]}")
    print(f"  latest long total {long_total[-1]} vs PIBT_2 {yoy[-1]}")
    print("  long nulls:", sum(v is None for v in long_total))

    data = {
        "meta": {
            "title": "Producto Interno Bruto Trimestral",
            "country": "México",
            "source": "INEGI. Sistema de Cuentas Nacionales de México. Producto Interno Bruto Trimestral. Año base 2018.",
            "sourceShort": "INEGI · Cuentas Nacionales",
            "updated": "2026-11-23",
            "updatedLabel": "23 de noviembre de 2026",
            "latest": "2026Q3",
            "latestLabel": "3T 2026",
            "preliminary": True,
            "baseYear": 2018,
            "methodology": "Series originales. Los valores trimestrales están anualizados (×4) y expresados en millones de pesos. Las variaciones anuales son oficiales del tabulado; las trimestrales se calculan sobre la serie original y no están ajustadas por estacionalidad.",
        },
        "quarters": qlabels,
        "total": {
            "real": [round(v, 3) if v is not None else None for v in real],
            "nominal": [round(v, 3) if v is not None else None for v in nominal],
            "yoy": [round(v, 4) if v is not None else None for v in yoy],
            "qoq": [round(v, 4) if v is not None else None for v in qoq],
            "nominalYoy": [round(v, 4) if v is not None else None for v in nominal_yoy],
            "deflatorYoy": [round(v, 4) if v is not None else None for v in deflator_yoy],
        },
        "long": {
            "quarters": long_labels,
            "total": [round(v, 4) if v is not None else None for v in long_total],
        },
        "composition": composition,
        "sectors": sectors + [taxes],
        "latest": latest,
    }

    OUT.mkdir(parents=True, exist_ok=True)
    js = "window.PIB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (OUT / "pib-data.js").write_text(js, encoding="utf-8")
    print(f"Wrote {OUT / 'pib-data.js'} ({len(js):,} bytes)")

    # Align the long activity series to the 1993-2026 window for the CSV.
    offset = len(long_labels) - n
    prim = aggregate_series(0, [11])
    sec = aggregate_series(0, [18])
    ter = aggregate_series(0, [137])
    csv_path = OUT / "pib_trimestral.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["trimestre", "pib_real_mdp_2018", "pib_nominal_mdp",
                    "var_anual_real_pct", "var_trimestral_real_pct",
                    "primarias_real_mdp", "secundarias_real_mdp", "terciarias_real_mdp",
                    "primarias_var_anual_pct", "secundarias_var_anual_pct", "terciarias_var_anual_pct"])
        for i, q in enumerate(qlabels):
            w.writerow([
                q,
                f"{real[i]:.3f}" if real[i] is not None else "",
                f"{nominal[i]:.3f}" if nominal[i] is not None else "",
                f"{yoy[i]:.4f}" if yoy[i] is not None else "",
                f"{qoq[i]:.4f}" if qoq[i] is not None else "",
                f"{prim[i]:.3f}", f"{sec[i]:.3f}", f"{ter[i]:.3f}",
                f"{long_prim[i + offset]:.4f}" if long_prim[i + offset] is not None else "",
                f"{long_sec[i + offset]:.4f}" if long_sec[i + offset] is not None else "",
                f"{long_ter[i + offset]:.4f}" if long_ter[i + offset] is not None else "",
            ])
    print(f"Wrote {csv_path}")

    wb2.close(); wb3.close(); wbr.close()


if __name__ == "__main__":
    main()
