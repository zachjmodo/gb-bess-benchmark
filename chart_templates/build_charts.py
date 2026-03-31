"""
GB BESS Benchmark – Chart Builder
==================================
Reads benchmark CSVs from a local directory and generates 9 self-contained
HTML charts using the Modo Energy visual style.

Usage:
    python build_charts.py                            # auto-detect CSV dir for previous month
    python build_charts.py --year 2026 --month 2
    python build_charts.py --csv-dir ../Monthly\ CSVs/2026-02
    python build_charts.py --output-dir /tmp

Each chart is a single HTML file with inline data and Plotly.js CDN.
"""

import argparse
import csv
import json
import calendar
from datetime import date
from dateutil.relativedelta import relativedelta
from pathlib import Path

# ── Modo Energy chart colours ────────────────────────────────────────────────
C = {
    "cm":           "#00B0F0",   # Capacity Market – bright blue
    "fr":           "#4338ca",   # Frequency Response – dark indigo
    "wholesale":    "#a074fb",   # Wholesale – Modo purple
    "bm":           "#c5aafd",   # Balancing Mechanism – light lilac
    "reserve":      "#f87171",   # Reserve – coral
    "imbalance":    "#b91e3d",   # Imbalance – deep red
    "da":           "#a074fb",   # Day-ahead – purple (matches wholesale)
    "id":           "#E59C58",   # Intraday – orange
    "increase":     "#27ac60",   # Waterfall increase – green
    "decrease":     "#e85f37",   # Waterfall decrease – orange-red
    "total":        "#a074fb",   # Waterfall totals – purple
    "bid_energy":   "#E03061",   # Bid energy – red
    "bid_system":   "#b91e3d",   # Bid system-flagged – dark red
    "offer_energy": "#81b1fe",   # Offer energy – light blue
    "offer_system": "#467ee4",   # Offer system-flagged – dark blue
    "dispatch_rate":"#E59C58",   # In-merit dispatch rate – orange
    "battery":      "#a074fb",   # Battery – purple
    "ccgt":         "#b91e3d",   # CCGT – dark red
    "wind":         "#2ecc71",   # Wind – bright green
    "epex":         "#DDDDDD",   # EPEX reference – light grey
    "dc_high":      "#E59C58",   # Dynamic Containment High – darker orange
    "dc_low":       "#f7c191",   # Dynamic Containment Low – lighter orange
    "dm_high":      "#467ee4",   # Dynamic Moderation High – darker blue
    "dm_low":       "#81b1fe",   # Dynamic Moderation Low – lighter blue
    "dr_high":      "#27ac60",   # Dynamic Regulation High – darker green
    "dr_low":       "#6cdd9c",   # Dynamic Regulation Low – lighter green
    "nqr":          "#467ee4",   # Negative Quick Reserve – blue
    "pqr":          "#e85f37",   # Positive Quick Reserve – red
    "jan":          "#467ee4",   # Scatter – previous month (blue)
    "feb":          "#e85f37",   # Scatter – current month (red/orange)
    "grid":         "#E8E8E8",
    "text":         "#333333",
    "subtext":      "#4a4a4a",
    "note":         "#AAAAAA",
}

# ── HTML shell ───────────────────────────────────────────────────────────────
def html_shell(title, header_html, subheader, script, source, note, extra_html=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;0,9..40,800;1,9..40,400&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet">
  <script src="https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.35.0/plotly.min.js"></script>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{ width: 100%; height: 100%; overflow: hidden; font-family: 'DM Sans', sans-serif; background: #FFFFFF; color: {C['text']}; }}
    .chart-wrapper {{ display: flex; flex-direction: column; width: 100%; height: 100%; padding: 24px 24px 16px 24px; }}
    .chart-header {{ margin-bottom: 2px; }}
    .chart-header h1 {{ font-size: 21px; font-weight: 400; line-height: 1.3; color: {C['text']}; margin: 0; }}
    .chart-header h1 b {{ font-weight: 700; }}
    .chart-subheader {{ font-size: 14px; font-weight: 400; color: {C['subtext']}; margin-top: 6px; line-height: 1.3; }}
    .toggle-row {{ display: flex; align-items: center; gap: 0; margin-top: 10px; margin-bottom: 2px; }}
    .toggle-btn {{ padding: 4px 12px; font-family: 'DM Sans', sans-serif; font-size: 11px; font-weight: 600; border: 1.5px solid {C['text']}; cursor: pointer; transition: all 0.15s; background: #fff; color: {C['text']}; }}
    .toggle-btn:first-child {{ border-radius: 6px 0 0 6px; border-right: none; }}
    .toggle-btn:last-child {{ border-radius: 0 6px 6px 0; }}
    .toggle-btn.active {{ background: {C['text']}; color: #fff; }}
    .toggle-btn:hover:not(.active) {{ background: #f5f5f5; }}
    #chart {{ flex: 1; min-height: 0; width: 100%; }}
    .chart-footer {{ display: flex; justify-content: space-between; align-items: flex-end; padding-top: 10px; gap: 16px; }}
    .chart-footer-left {{ display: flex; flex-direction: column; gap: 2px; flex: 1; }}
    .chart-source {{ font-size: 11px; color: {C['note']}; line-height: 1.4; }}
    .chart-note {{ font-size: 11px; color: {C['note']}; line-height: 1.4; }}
    .chart-wordmark {{ font-size: 22px; font-weight: 700; color: {C['text']}; letter-spacing: 0.25em; white-space: nowrap; text-transform: uppercase; }}
  </style>
</head>
<body>
  <div class="chart-wrapper">
    <div class="chart-header">
      <h1>{header_html}</h1>
      <div class="chart-subheader">{subheader}</div>
    </div>
{extra_html}    <div id="chart"></div>
    <div class="chart-footer">
      <div class="chart-footer-left">
        <div class="chart-source">Source: {source}</div>
        <div class="chart-note">Note: {note}</div>
      </div>
      <div class="chart-wordmark">MODOENERGY</div>
    </div>
  </div>
  <script>
{script}
  </script>
</body>
</html>"""


# ── Helpers ──────────────────────────────────────────────────────────────────
def j(obj):
    """Compact JSON encode."""
    return json.dumps(obj, separators=(",", ":"))


def csv_to_rows(csv_path):
    """Return list of dicts from a CSV file."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def month_label(d):
    """'Feb-25' style label."""
    return d.strftime("%b-%y") if isinstance(d, date) else d


# ── Chart builders ───────────────────────────────────────────────────────────

def build_chart_1(csv_path, prev_month_name, cur_month_name):
    """Revenue stack – stacked bar, 13 months."""
    rows = csv_to_rows(csv_path)
    months = [r["Month"] for r in rows]
    cm = [float(r.get("Capacity Market", 0) or 0) for r in rows]
    fr = [float(r.get("Frequency Response", 0) or 0) for r in rows]
    wholesale = [float(r.get("Wholesale", 0) or 0) for r in rows]
    bm = [float(r.get("Balancing Mechanism", 0) or 0) for r in rows]
    reserve = [float(r.get("Reserve", 0) or 0) for r in rows]
    imbalance = [float(r.get("Imbalance", 0) or 0) for r in rows]
    totals = [sum(x) for x in zip(cm, fr, wholesale, bm, reserve, imbalance)]
    total_labels = [f"£{round(t/1000)}k" for t in totals]
    min_val = min(min(cm), min(fr), min(wholesale), min(bm), min(reserve), min(imbalance), 0)
    lo = (int(min_val / 10000) - 1) * 10000 if min_val < 0 else 0

    last_total_k = round(totals[-1] / 1000)
    header = (
        f'<b style="color:{C["wholesale"]}">Wholesale</b> losses drag revenues '
        f"to £{last_total_k}k/MW/year, the lowest in the index's history"
    )

    script = f"""
    var months = {j(months)};
    var cm = {j(cm)};
    var fr = {j(fr)};
    var wholesale = {j(wholesale)};
    var bm = {j(bm)};
    var reserve = {j(reserve)};
    var imbalance = {j(imbalance)};
    var totalLabels = {j(total_labels)};

    var commonBar = {{
      type: 'bar', hovertemplate: '%{{data.name}}: £%{{y:,.0f}}<extra></extra>'
    }};
    var trace1 = Object.assign({{}}, commonBar, {{
      x: months, y: cm, name: 'Capacity Market', marker: {{ color: '{C["cm"]}' }}
    }});
    var trace2 = Object.assign({{}}, commonBar, {{
      x: months, y: fr, name: 'Frequency Response', marker: {{ color: '{C["fr"]}' }}
    }});
    var trace3 = Object.assign({{}}, commonBar, {{
      x: months, y: wholesale, name: 'Wholesale', marker: {{ color: '{C["wholesale"]}' }}
    }});
    var trace4 = Object.assign({{}}, commonBar, {{
      x: months, y: bm, name: 'Balancing Mechanism', marker: {{ color: '{C["bm"]}' }}
    }});
    var trace5 = Object.assign({{}}, commonBar, {{
      x: months, y: reserve, name: 'Reserve', marker: {{ color: '{C["reserve"]}' }}
    }});
    var trace6 = Object.assign({{}}, commonBar, {{
      x: months, y: imbalance, name: 'Imbalance', marker: {{ color: '{C["imbalance"]}' }},
      text: totalLabels, textposition: 'outside',
      textfont: {{ family: 'DM Sans', size: 11, color: '{C["text"]}' }}, cliponaxis: false
    }});

    var layout = {{
      barmode: 'stack', bargap: 0.25,
      margin: {{ t: 10, r: 20, b: 40, l: 0, pad: 0 }},
      font: {{ family: 'DM Sans' }},
      hovermode: 'x unified',
      legend: {{ orientation: 'h', x: 0, xanchor: 'left', y: 1.02, yanchor: 'bottom',
                 font: {{ size: 12 }}, traceorder: 'reversed' }},
      xaxis: {{ tickfont: {{ size: 11 }}, fixedrange: true }},
      yaxis: {{
        automargin: true, gridcolor: '{C["grid"]}', zeroline: true,
        zerolinecolor: '{C["grid"]}',
        tickvals: Array.from({{length: 12}}, function(_, i) {{ return (i-2)*10000 }}),
        ticktext: Array.from({{length: 12}}, function(_, i) {{
          var v = (i-2)*10000; return (v<0?'-':'') + '£' + Math.abs(v/1000) + 'k';
        }}),
        separatethousands: true, fixedrange: true,
        range: [{lo}, 90000]
      }},
      plot_bgcolor: 'rgba(0,0,0,0)', paper_bgcolor: 'rgba(0,0,0,0)'
    }};

    Plotly.newPlot('chart', [trace1,trace2,trace3,trace4,trace5,trace6], layout,
      {{ responsive: true, displayModeBar: false, staticPlot: false }});
    window.addEventListener('resize', function() {{ Plotly.Plots.resize('chart'); }});
"""
    return html_shell(
        "Revenue Stack – GB BESS Benchmark",
        header,
        "Revenues (£k/MW/year)",
        script,
        "Modo Energy",
        f"Note: ME BESS GB revenues since {months[0]}",
    )


def build_chart_2(csv_path, prev_month_name, cur_month_name):
    """Waterfall – month-on-month changes."""
    rows = csv_to_rows(csv_path)
    labels_raw = [r["Market"] for r in rows]
    values_raw = [float(r["Change"] or 0) for r in rows]

    # Expect: [prev_month_total=0, delta1, delta2, ..., cur_month_total]
    feb_total = values_raw[-1]
    deltas = [(labels_raw[i], values_raw[i]) for i in range(1, len(rows) - 1)]
    jan_total = feb_total - sum(v for _, v in deltas)

    script = f"""
    var febTotal = {feb_total};
    var deltas = {j([{"label": l.replace(" ", "<br>") if len(l) > 10 else l, "value": v} for l, v in deltas])};
    var janTotal = febTotal - deltas.reduce(function(s,d){{ return s+d.value; }}, 0);

    var xLabels = ['{prev_month_name}'];
    var bases = [0], heights = [janTotal];
    var colors = ['{C["total"]}'];
    var labels = ['£' + Math.round(janTotal/1000) + 'k'];
    var runningTop = janTotal;

    deltas.forEach(function(d) {{
      xLabels.push(d.label);
      if (d.value < 0) {{
        bases.push(runningTop + d.value);
        heights.push(Math.abs(d.value));
        colors.push('{C["decrease"]}');
        labels.push('-£' + (Math.abs(d.value)/1000).toFixed(1) + 'k');
      }} else {{
        bases.push(runningTop);
        heights.push(d.value);
        colors.push('{C["increase"]}');
        labels.push('£' + (d.value/1000).toFixed(1) + 'k');
      }}
      runningTop += d.value;
    }});

    xLabels.push('{cur_month_name}');
    bases.push(0); heights.push(febTotal);
    colors.push('{C["total"]}');
    labels.push('£' + Math.round(febTotal/1000) + 'k');

    var baseTrace = {{
      x: xLabels, y: bases, type: 'bar',
      marker: {{ color: 'rgba(0,0,0,0)' }}, hoverinfo: 'skip', showlegend: false
    }};
    var barTrace = {{
      x: xLabels, y: heights, type: 'bar',
      marker: {{ color: colors }}, text: labels, textposition: 'outside',
      textfont: {{ family: 'DM Sans', size: 11, color: '{C["text"]}' }},
      cliponaxis: false, hovertemplate: '%{{x}}: %{{text}}<extra></extra>', showlegend: false
    }};
    var connX = [], connY = [], run = janTotal;
    for (var i = 0; i < deltas.length; i++) {{
      connX.push(xLabels[i], xLabels[i+1], null);
      connY.push(run, run, null); run += deltas[i].value;
    }}
    connX.push(xLabels[xLabels.length-2], xLabels[xLabels.length-1], null);
    connY.push(run, run, null);
    var connTrace = {{
      x: connX, y: connY, type: 'scatter', mode: 'lines',
      line: {{ color: '{C["grid"]}', width: 1, dash: 'dot' }},
      hoverinfo: 'skip', showlegend: false
    }};

    var layout = {{
      hovermode: 'closest', font: {{ family: 'DM Sans' }},
      margin: {{ t: 30, r: 20, b: 40, l: 0, pad: 0 }},
      showlegend: false, barmode: 'stack', bargap: 0.3,
      xaxis: {{ tickfont: {{ size: 11 }}, fixedrange: true }},
      yaxis: {{
        automargin: true, gridcolor: '{C["grid"]}', zeroline: true,
        zerolinecolor: '{C["grid"]}', tickprefix: '£', separatethousands: true,
        fixedrange: true
      }},
      plot_bgcolor: 'rgba(0,0,0,0)', paper_bgcolor: 'rgba(0,0,0,0)'
    }};
    Plotly.newPlot('chart', [baseTrace, barTrace, connTrace], layout,
      {{ responsive: true, displayModeBar: false, staticPlot: false }});
    window.addEventListener('resize', function() {{ Plotly.Plots.resize('chart'); }});
"""
    # Find the largest decrease for the header
    biggest = max(deltas, key=lambda d: abs(d[0] == "Wholesale" and d[1]))
    bm_delta = next((d for d in deltas if "Balancing" in d[0]), None)
    header_parts = []
    for label, val in deltas:
        if val > 0:
            header_parts.append(
                f'The <b style="color:{C["increase"]}">{label}</b> was the only service to grow, '
                f'partially offsetting a £{abs(deltas[0][1]/1000):.1f}k/MW/year '
                f'<b style="color:{C["decrease"]}">{deltas[0][0].lower()}</b> reduction'
            )
            break
    header = header_parts[0] if header_parts else "Monthly revenue changes"

    return html_shell(
        "Waterfall – GB BESS Benchmark",
        header,
        "Changes in revenue (£k/MW/year)",
        script,
        "Modo Energy",
        f"Note: Changes in monthly revenue from {prev_month_name} to {cur_month_name}, split by market",
    )


def build_chart_3(csv_path, months_list):
    """Monthly spreads – grouped bar."""
    from datetime import datetime as _dt
    rows = csv_to_rows(csv_path)
    raw_months = [r["Month"] for r in rows]
    months = []
    for m in raw_months:
        try:
            dt = _dt.strptime(m, "%d/%m/%Y")
            months.append(dt.strftime("%b '%y"))
        except Exception:
            months.append(m)
    da = [float(r.get("Average Daily day-ahead Spread (GBP/MWh)", 0) or 0) for r in rows]
    intraday = [float(r.get("Average Daily intraday Spread (GBP/MWh)", 0) or 0) for r in rows]

    header = (
        f'<b style="color:{C["id"]}">Intraday</b> and <b style="color:{C["da"]}">Day-ahead</b> '
        f"wholesale price spreads fell to their lowest since February 2024"
    )

    script = f"""
    var months = {j(months)};
    var da = {j(da)};
    var id = {j(intraday)};
    var trace1 = {{
      x: months, y: da, name: 'Day-ahead', type: 'bar',
      marker: {{ color: '{C["da"]}' }},
      hovertemplate: 'Day-ahead: £%{{y:.2f}}<extra></extra>'
    }};
    var trace2 = {{
      x: months, y: id, name: 'Intraday', type: 'bar',
      marker: {{ color: '{C["id"]}' }},
      hovertemplate: 'Intraday: £%{{y:.2f}}<extra></extra>'
    }};
    var layout = {{
      barmode: 'group', bargap: 0.25,
      margin: {{ t: 10, r: 20, b: 40, l: 0, pad: 0 }},
      font: {{ family: 'DM Sans' }}, hovermode: 'x unified',
      legend: {{ orientation: 'h', x: 0, xanchor: 'left', y: 1.02, yanchor: 'bottom', font: {{ size: 12 }} }},
      xaxis: {{ tickfont: {{ size: 11 }}, fixedrange: true }},
      yaxis: {{
        automargin: true, gridcolor: '{C["grid"]}', zeroline: true,
        zerolinecolor: '{C["grid"]}', tickprefix: '£',
        separatethousands: true, fixedrange: true
      }},
      plot_bgcolor: 'rgba(0,0,0,0)', paper_bgcolor: 'rgba(0,0,0,0)'
    }};
    Plotly.newPlot('chart', [trace1, trace2], layout,
      {{ responsive: true, displayModeBar: false, staticPlot: false }});
    window.addEventListener('resize', function() {{ Plotly.Plots.resize('chart'); }});
"""
    return html_shell(
        "Monthly Spreads – GB BESS Benchmark",
        header,
        "Monthly price spreads (£/MWh)",
        script,
        "Nordpool N2EX, EPEX",
        f"Note: Monthly average daily wholesale price spreads since {months[0]}",
    )


def build_chart_4(csv_path, start_date, end_date):
    """Wholesale prices – two-panel line chart."""
    rows = csv_to_rows(csv_path)

    intra_x, intra_y, da_x, da_y = [], [], [], []
    for r in rows:
        dt = r["start_time"]
        intra_val = r.get("intraday", "")
        da_val = r.get("day_ahead", "")
        if intra_val:
            intra_x.append(dt)
            intra_y.append(float(intra_val))
        if da_val:
            da_x.append(dt)
            da_y.append(float(da_val))

    x_start = start_date.strftime("%Y-%m-%d")
    x_end = (end_date + relativedelta(days=1)).strftime("%Y-%m-%d")

    header = (
        f'Most of the month was flat, with no <b style="color:{C["da"]}">day-ahead</b> price '
        f'exceeding £131/MWh and <b style="color:{C["id"]}">intraday</b> dipping below zero just four times'
    )

    script = f"""
    var intra_x = {j(intra_x)};
    var intra_y = {j(intra_y)};
    var da_x = {j(da_x)};
    var da_y = {j(da_y)};

    var traceIntra = {{
      x: intra_x, y: intra_y, type: 'scatter', mode: 'lines',
      name: 'EPEX Intraday Continuous RPD HH',
      line: {{ color: '{C["id"]}', width: 1.5 }}, yaxis: 'y',
      hovertemplate: '£%{{y:.2f}}/MWh<extra>Intraday</extra>'
    }};
    var traceDA = {{
      x: da_x, y: da_y, type: 'scatter', mode: 'lines',
      name: 'N2EX Day Ahead Hourly',
      line: {{ color: '{C["da"]}', width: 1.5 }}, yaxis: 'y2',
      hovertemplate: '£%{{y:.2f}}/MWh<extra>Day-ahead</extra>'
    }};

    var allY = intra_y.concat(da_y);
    var yMax = Math.ceil(Math.max.apply(null, allY) / 50) * 50 + 10;

    var layout = {{
      hovermode: 'x unified', font: {{ family: 'DM Sans' }},
      margin: {{ t: 30, r: 20, b: 40, l: 0, pad: 0 }},
      showlegend: false,
      grid: {{ rows: 2, columns: 1, subplots: [['xy'],['xy2']], roworder: 'top to bottom', ygap: 0.12 }},
      xaxis: {{
        range: ['{x_start}', '{x_end}'], tickfont: {{ size: 11 }}, fixedrange: true,
        gridcolor: '{C["grid"]}',
        dtick: 604800000, tick0: '{x_start}', tickformat: '%b %e'
      }},
      yaxis: {{
        automargin: true, gridcolor: '{C["grid"]}', zeroline: true,
        zerolinecolor: '{C["grid"]}', tickprefix: '\\u00a3',
        separatethousands: true, fixedrange: true, range: [0, yMax], domain: [0.55, 1]
      }},
      yaxis2: {{
        automargin: true, gridcolor: '{C["grid"]}', zeroline: true,
        zerolinecolor: '{C["grid"]}', tickprefix: '\\u00a3',
        separatethousands: true, fixedrange: true, range: [0, yMax],
        domain: [0, 0.42], anchor: 'x'
      }},
      annotations: [
        {{ text: '<b>Intraday</b>', x: 0, xref: 'paper', xanchor: 'left',
           y: 1, yref: 'paper', yanchor: 'bottom', showarrow: false,
           font: {{ family: 'DM Sans', size: 13, color: '{C["id"]}' }} }},
        {{ text: '<b>Day-ahead</b>', x: 0, xref: 'paper', xanchor: 'left',
           y: 0.44, yref: 'paper', yanchor: 'bottom', showarrow: false,
           font: {{ family: 'DM Sans', size: 13, color: '{C["da"]}' }} }}
      ],
      plot_bgcolor: 'rgba(0,0,0,0)', paper_bgcolor: 'rgba(0,0,0,0)'
    }};
    Plotly.newPlot('chart', [traceIntra, traceDA], layout,
      {{ responsive: true, displayModeBar: false, staticPlot: false }});
    window.addEventListener('resize', function() {{ Plotly.Plots.resize('chart'); }});
"""
    m1 = start_date.strftime("%b")
    m2 = end_date.strftime("%b %Y")
    return html_shell(
        "Wholesale Prices – GB BESS Benchmark",
        header,
        "Wholesale power price (£/MWh)",
        script,
        "EPEX, Nordpool N2EX",
        f"Note: N2EX Day Ahead Hourly prices and EPEX Intraday Continuous RPD Half-Hourly prices from {m1} – {m2}",
    )


def build_chart_5(csv_path, prev_month_name, cur_month_name):
    """Residual demand scatter."""
    rows = csv_to_rows(csv_path)
    prev_x, prev_y, prev_s, cur_x, cur_y, cur_s = [], [], [], [], [], []
    for r in rows:
        month_val = r.get("month", "")
        rd = float(r.get("residual_demand", 0) or 0) / 1000  # MW → GW
        price = float(r.get("wholesale_price", 0) or 0)
        wind = float(r.get("wind_generation", 0) or 0)
        sz = max(3, wind / 500)
        if prev_month_name.lower() in month_val.lower():
            prev_x.append(rd); prev_y.append(price); prev_s.append(sz)
        else:
            cur_x.append(rd); cur_y.append(price); cur_s.append(sz)

    header = (
        f"High wind kept residual demand suppressed, limiting price volatility "
        f'in <b style="color:{C["feb"]}">{cur_month_name}</b>'
    )

    script = f"""
    var prev_x={j(prev_x)}, prev_y={j(prev_y)}, prev_s={j(prev_s)};
    var cur_x={j(cur_x)}, cur_y={j(cur_y)}, cur_s={j(cur_s)};

    var t1 = {{
      x: prev_x, y: prev_y, type: 'scatter', mode: 'markers',
      name: '{prev_month_name}',
      marker: {{ color: '{C["jan"]}', size: prev_s, opacity: 0.5 }},
      hovertemplate: 'Residual demand: %{{x:.1f}} GW<br>Price: £%{{y:.2f}}/MWh<extra>{prev_month_name}</extra>'
    }};
    var t2 = {{
      x: cur_x, y: cur_y, type: 'scatter', mode: 'markers',
      name: '{cur_month_name}',
      marker: {{ color: '{C["feb"]}', size: cur_s, opacity: 0.5 }},
      hovertemplate: 'Residual demand: %{{x:.1f}} GW<br>Price: £%{{y:.2f}}/MWh<extra>{cur_month_name}</extra>'
    }};
    var layout = {{
      hovermode: 'closest', font: {{ family: 'DM Sans' }},
      margin: {{ t: 10, r: 20, b: 50, l: 0, pad: 0 }},
      legend: {{ orientation: 'h', x: 0, xanchor: 'left', y: 1.02, yanchor: 'bottom', font: {{ size: 12 }} }},
      xaxis: {{ title: {{ text: 'Residual demand (GW)', font: {{ size: 12 }} }},
               tickfont: {{ size: 11 }}, gridcolor: '{C["grid"]}', fixedrange: true }},
      yaxis: {{ automargin: true, tickprefix: '£', gridcolor: '{C["grid"]}',
               zeroline: false, fixedrange: true }},
      plot_bgcolor: 'rgba(0,0,0,0)', paper_bgcolor: 'rgba(0,0,0,0)'
    }};
    Plotly.newPlot('chart', [t1, t2], layout,
      {{ responsive: true, displayModeBar: false, staticPlot: false }});
    window.addEventListener('resize', function() {{ Plotly.Plots.resize('chart'); }});
"""
    return html_shell(
        "Residual Demand – GB BESS Benchmark",
        header,
        "Residual demand vs intraday price",
        script,
        "Modo Energy",
        f"Note: Residual demand vs EPEX intraday HH RPD price in {prev_month_name} and {cur_month_name}, circle size represents wind generation",
    )


def _parse_num(v):
    """Parse a number that may have commas."""
    if not v:
        return 0
    return float(str(v).replace(",", ""))


def build_chart_6(csv_path, cur_month_name):
    """Dispatch rates – stacked bar + line."""
    rows = csv_to_rows(csv_path)
    # Month column comes as "2024-11-01 00:00:00" – format to "Nov '24"
    raw_months = [r["month"] for r in rows]
    months = []
    for m in raw_months:
        try:
            from datetime import datetime
            dt = datetime.strptime(m.split(" ")[0], "%Y-%m-%d")
            months.append(dt.strftime("%b '%y"))
        except Exception:
            months.append(m)
    # Filter out rows where all values are zero/empty (placeholder months)
    rows = [r for r in rows if any(
        _parse_num(r.get(k, 0)) != 0
        for k in ["Dispatch rate", "Bid (energy)", "Offer (energy)"]
    )]
    rate = [float(r.get("Dispatch rate", 0) or 0) for r in rows]
    bid_e = [_parse_num(r.get("Bid (energy)", 0)) / 1000 for r in rows]
    bid_s = [_parse_num(r.get("Bid (system-flagged)", 0)) / 1000 for r in rows]
    off_e = [_parse_num(r.get("Offer (energy)", 0)) / 1000 for r in rows]
    off_s = [_parse_num(r.get("Offer (system-flagged)", 0)) / 1000 for r in rows]

    totals = [round(a+b+c+d, 1) for a,b,c,d in zip(bid_e, bid_s, off_e, off_s)]
    total_labels = [str(round(t)) for t in totals]
    last_rate = rate[-1] if rate else 0
    last_offer = round(off_e[-1] + off_s[-1])

    header = (
        f'The <b style="color:{C["dispatch_rate"]}">in-merit dispatch rate</b> fell to {last_rate:.1f}%, '
        f'with <b style="color:{C["offer_energy"]}">Offer</b> volumes reaching a record {last_offer} GWh'
    )

    script = f"""
    var months={j(months)};
    var bid_energy={j(bid_e)}, bid_system={j(bid_s)};
    var offer_energy={j(off_e)}, offer_system={j(off_s)};
    var dispatch_rate={j(rate)};
    var totalLabels={j(total_labels)};

    var data = [
      {{ x:months, y:bid_energy, type:'bar', name:'Bid (energy)',
         marker:{{color:'{C["bid_energy"]}'}}, hovertemplate:'%{{y:.1f}} GWh<extra>Bid (energy)</extra>' }},
      {{ x:months, y:bid_system, type:'bar', name:'Bid (system-flagged)',
         marker:{{color:'{C["bid_system"]}'}}, hovertemplate:'%{{y:.1f}} GWh<extra>Bid (system-flagged)</extra>' }},
      {{ x:months, y:offer_energy, type:'bar', name:'Offer (energy)',
         marker:{{color:'{C["offer_energy"]}'}}, hovertemplate:'%{{y:.1f}} GWh<extra>Offer (energy)</extra>' }},
      {{ x:months, y:offer_system, type:'bar', name:'Offer (system-flagged)',
         marker:{{color:'{C["offer_system"]}'}}, hovertemplate:'%{{y:.1f}} GWh<extra>Offer (system-flagged)</extra>' }},
      {{ x:months, y:dispatch_rate, type:'scatter', mode:'lines+markers', name:'In-merit dispatch rate',
         yaxis:'y2', line:{{color:'{C["dispatch_rate"]}',width:2.5}}, marker:{{size:6,color:'{C["dispatch_rate"]}'}},
         hovertemplate:'%{{y:.1f}}%<extra>In-merit dispatch rate</extra>' }},
      {{ x:months, y:totalLabels.map(Number), type:'scatter', mode:'text', text:totalLabels,
         textposition:'top center', textfont:{{size:11,color:'{C["text"]}',family:'DM Sans'}},
         showlegend:false, hoverinfo:'skip', cliponaxis:false }}
    ];
    var layout = {{
      barmode:'stack', bargap:0.3,
      margin:{{t:10,r:60,b:40,l:0,pad:0}},
      font:{{family:'DM Sans, sans-serif'}}, hovermode:'x unified',
      legend:{{orientation:'h',x:0,xanchor:'left',y:1.02,yanchor:'bottom',font:{{size:12}},traceorder:'normal'}},
      xaxis:{{tickfont:{{size:11}},gridcolor:'rgba(0,0,0,0)',zeroline:false}},
      yaxis:{{
        title:{{text:'Dispatched volume (GWh)',font:{{size:12}}}},
        automargin:true, separatethousands:true,
        gridcolor:'{C["grid"]}', zeroline:false, showline:false,
        range:[0,300], tickvals:[0,50,100,150,200,250,300]
      }},
      yaxis2:{{
        title:{{text:'In-merit dispatch rate (%)',font:{{size:12}}}},
        overlaying:'y', side:'right', range:[0,24],
        tickvals:[0,4,8,12,16,20,24], ticksuffix:'%',
        automargin:true, gridcolor:'rgba(0,0,0,0)', zeroline:false,
        showgrid:false, showline:false
      }}
    }};
    Plotly.newPlot('chart', data, layout, {{responsive:true,displayModeBar:false,staticPlot:false}});
    window.addEventListener('resize', function(){{ Plotly.Plots.resize('chart'); }});
"""
    return html_shell(
        "Dispatch Rates – GB BESS Benchmark",
        header,
        "Dispatched volume and in-merit dispatch rate",
        script,
        "Elexon, Modo Energy",
        "Note: Dispatched battery volume in the Balancing Mechanism each month, and the in-merit dispatch rate",
    )


def _parse_price_data(csv_path):
    """Parse offers_full or bids_full CSV into grouped series."""
    rows = csv_to_rows(csv_path)
    groups = {}
    for r in rows:
        fuel = r.get("fuel", "")
        if fuel not in groups:
            groups[fuel] = {"x": [], "y": []}
        groups[fuel]["x"].append(r.get("datetime", ""))
        try:
            groups[fuel]["y"].append(round(float(r.get("Price", 0)), 2))
        except (ValueError, TypeError):
            groups[fuel]["y"].append(None)
    return groups


def build_chart_7(offers_csv, bids_csv, cur_month_name):
    """Offer/Bid prices – scatter + rolling avg with toggle."""
    offers = _parse_price_data(offers_csv)
    bids = _parse_price_data(bids_csv)

    header = "Accepted <b>Offer</b> and <b>Bid</b> prices in the Balancing Mechanism"

    data_js = ""
    for prefix, data in [("offer", offers), ("bid", bids)]:
        for key, var_suffix in [
            ("Battery", "bat"), ("Battery average", "bat_avg"),
            ("CCGT", "ccgt"), ("CCGT average", "ccgt_avg"),
            ("EPEX Intraday price", "epex"),
            ("Wind", "wind"), ("Wind average", "wind_avg"),
        ]:
            if key in data:
                data_js += f"    var {prefix}_{var_suffix}_x = {j(data[key]['x'])};\n"
                data_js += f"    var {prefix}_{var_suffix}_y = {j(data[key]['y'])};\n"

    script = f"""
{data_js}
    var layout = {{
      margin: {{ t: 10, r: 20, b: 40, l: 0, pad: 0 }},
      font: {{ family: 'DM Sans, sans-serif' }},
      hovermode: 'x unified',
      legend: {{ orientation: 'h', x: 0, xanchor: 'left', y: 1.02, yanchor: 'bottom',
                 font: {{ size: 12 }}, traceorder: 'normal' }},
      xaxis: {{ tickfont: {{ size: 11 }}, gridcolor: 'rgba(0,0,0,0)', zeroline: false, type: 'date' }},
      yaxis: {{ tickprefix: '\\u00a3', automargin: true, separatethousands: true,
                gridcolor: '{C["grid"]}', zeroline: false, showline: false, range: [0, 250] }}
    }};

    function calcRange() {{
      var min=Infinity, max=-Infinity;
      for (var i=0;i<arguments.length;i++)
        for (var j=0;j<arguments[i].length;j++) {{
          var v=arguments[i][j];
          if (v!=null&&isFinite(v)) {{ if(v<min) min=v; if(v>max) max=v; }}
        }}
      var lo = min<0 ? Math.floor(min/10)*10-5 : 0;
      return [lo, Math.ceil(max/10)*10+10];
    }}

    function mkTrace(x,y,name,color,mode,opts) {{
      var t = {{x:x,y:y,type:'scatter',mode:mode,name:name}};
      if (mode==='markers') {{
        t.marker={{color:color,size:3,opacity:0.12}};
        t.showlegend=false;
      }} else {{
        t.line={{color:color,width:2}};
        t.showlegend=true;
      }}
      t.hovertemplate='\\u00a3%{{y:.1f}}/MWh<extra>'+name+'</extra>';
      return Object.assign(t, opts||{{}});
    }}

    function offerTraces() {{
      return [
        mkTrace(offer_bat_x,offer_bat_y,'Battery','{C["battery"]}','markers',{{legendgroup:'bat'}}),
        mkTrace(offer_bat_avg_x,offer_bat_avg_y,'Battery','{C["battery"]}','lines',{{legendgroup:'bat'}}),
        mkTrace(offer_ccgt_x,offer_ccgt_y,'CCGT','{C["ccgt"]}','markers',{{legendgroup:'ccgt'}}),
        mkTrace(offer_ccgt_avg_x,offer_ccgt_avg_y,'CCGT','{C["ccgt"]}','lines',{{legendgroup:'ccgt'}}),
        mkTrace(offer_epex_x,offer_epex_y,'EPEX Intraday price','{C["epex"]}','lines',{{}})
      ];
    }}

    function bidTraces() {{
      return [
        mkTrace(bid_bat_x,bid_bat_y,'Battery','{C["battery"]}','markers',{{legendgroup:'bat'}}),
        mkTrace(bid_bat_avg_x,bid_bat_avg_y,'Battery','{C["battery"]}','lines',{{legendgroup:'bat'}}),
        mkTrace(bid_ccgt_x,bid_ccgt_y,'CCGT','{C["ccgt"]}','markers',{{legendgroup:'ccgt'}}),
        mkTrace(bid_ccgt_avg_x,bid_ccgt_avg_y,'CCGT','{C["ccgt"]}','lines',{{legendgroup:'ccgt'}}),
        mkTrace(bid_wind_x,bid_wind_y,'Wind','{C["wind"]}','markers',{{legendgroup:'wind'}}),
        mkTrace(bid_wind_avg_x,bid_wind_avg_y,'Wind','{C["wind"]}','lines',{{legendgroup:'wind'}}),
        mkTrace(bid_epex_x,bid_epex_y,'EPEX Intraday price','{C["epex"]}','lines',{{}})
      ];
    }}

    function showOffers() {{
      document.getElementById('btn-offers').classList.add('active');
      document.getElementById('btn-bids').classList.remove('active');
      document.getElementById('chart-note').textContent =
        'Note: Accepted prices for battery energy storage systems and CCGTs in the Balancing Mechanism in {cur_month_name}. Solid lines are the daily rolling average, EPEX intraday price in grey';
      layout.yaxis.range = calcRange(offer_bat_avg_y, offer_ccgt_avg_y, offer_epex_y);
      Plotly.react('chart', offerTraces(), layout, {{responsive:true,displayModeBar:false,staticPlot:false}});
    }}

    function showBids() {{
      document.getElementById('btn-bids').classList.add('active');
      document.getElementById('btn-offers').classList.remove('active');
      document.getElementById('chart-note').textContent =
        'Note: Accepted prices for battery energy storage systems, CCGTs and Wind in the Balancing Mechanism in {cur_month_name}. Solid lines are the daily rolling average, EPEX intraday price in grey';
      layout.yaxis.range = calcRange(bid_bat_avg_y, bid_ccgt_avg_y, bid_wind_avg_y, bid_epex_y);
      Plotly.react('chart', bidTraces(), layout, {{responsive:true,displayModeBar:false,staticPlot:false}});
    }}

    layout.yaxis.range = calcRange(offer_bat_avg_y, offer_ccgt_avg_y, offer_epex_y);
    Plotly.newPlot('chart', offerTraces(), layout, {{responsive:true,displayModeBar:false,staticPlot:false}});
    window.addEventListener('resize', function(){{ Plotly.Plots.resize('chart'); }});
"""
    toggle_html = '    <div class="toggle-row">\n      <button class="toggle-btn active" id="btn-offers" onclick="showOffers()">Offers</button>\n      <button class="toggle-btn" id="btn-bids" onclick="showBids()">Bids</button>\n    </div>\n'

    return html_shell(
        "BM Offer & Bid Prices – GB BESS Benchmark",
        header,
        "Volume weighted price (£/MWh)",
        script,
        "Modo Energy",
        f"Note: Accepted prices for battery energy storage systems and CCGTs in the Balancing Mechanism in {cur_month_name}. Solid lines are the daily rolling average, EPEX intraday price in grey",
        extra_html=toggle_html,
    )


def build_chart_8(csv_path):
    """FR prices – multi-line."""
    rows = csv_to_rows(csv_path)
    months = [r["Month"] for r in rows]

    # Map sheet columns to display names and color keys
    col_map = [
        ("DCH", "Dynamic Containment High", "dc_high"),
        ("DCL", "Dynamic Containment Low", "dc_low"),
        ("DMH", "Dynamic Moderation High", "dm_high"),
        ("DML", "Dynamic Moderation Low", "dm_low"),
        ("DRH", "Dynamic Regulation High", "dr_high"),
        ("DRL", "Dynamic Regulation Low", "dr_low"),
    ]

    series_data = []
    for col, name, ckey in col_map:
        vals = [float(r.get(col, 0) or 0) for r in rows]
        series_data.append({"name": name, "y": vals, "color": C[ckey]})

    header = (
        f'Frequency response prices fell across all services, with '
        f'<b style="color:{C["dc_high"]}">Dynamic Containment</b> seeing the steepest falls'
    )

    script = f"""
    var months = {j(months)};
    var series = {j(series_data)};

    var data = series.map(function(s) {{
      return {{
        x: months, y: s.y, type: 'scatter', mode: 'lines+markers',
        name: s.name, line: {{ color: s.color, width: 2.5 }},
        marker: {{ size: 5, color: s.color }},
        hovertemplate: '£%{{y:.2f}}/MW/hour<extra>' + s.name + '</extra>'
      }};
    }});

    var layout = {{
      hovermode: 'x unified', font: {{ family: 'DM Sans' }},
      margin: {{ t: 10, r: 20, b: 40, l: 0, pad: 0 }},
      legend: {{ orientation: 'h', x: 0, xanchor: 'left', y: 1.02, yanchor: 'bottom',
                 font: {{ size: 11 }}, traceorder: 'normal' }},
      xaxis: {{ tickfont: {{ size: 11 }}, gridcolor: 'rgba(0,0,0,0)', zeroline: false }},
      yaxis: {{
        automargin: true, gridcolor: '{C["grid"]}', zeroline: true,
        zerolinecolor: '{C["grid"]}', tickprefix: '£',
        separatethousands: true, fixedrange: true
      }},
      plot_bgcolor: 'rgba(0,0,0,0)', paper_bgcolor: 'rgba(0,0,0,0)'
    }};
    Plotly.newPlot('chart', data, layout, {{responsive:true,displayModeBar:false,staticPlot:false}});
    window.addEventListener('resize', function(){{ Plotly.Plots.resize('chart'); }});
"""
    return html_shell(
        "FR Prices – GB BESS Benchmark",
        header,
        "Clearing price (£/MW/hour)",
        script,
        "NESO",
        f"Note: Monthly average ancillary services clearing prices since {months[0]}",
    )


def build_chart_9(csv_path):
    """Quick Reserve – dual line."""
    rows = csv_to_rows(csv_path)
    months = [r["deliveryStart"] for r in rows]
    pqr = [float(r.get("Positive Quick Reserve - Clearing Price", 0) or 0) for r in rows]
    nqr = [float(r.get("Negative Quick Reserve - Clearing Price", 0) or 0) for r in rows]

    header = "Quick Reserve prices continued to decline, reaching their lowest level since the service launched"

    script = f"""
    var months = {j(months)};
    var nqr = {j(nqr)};
    var pqr = {j(pqr)};

    var data = [
      {{ x:months, y:nqr, type:'scatter', mode:'lines+markers',
         name:'Negative Quick Reserve', line:{{color:'{C["nqr"]}',width:2.5}},
         marker:{{size:6,color:'{C["nqr"]}'}},
         hovertemplate:'£%{{y:.2f}}/MW/hour<extra>NQR</extra>' }},
      {{ x:months, y:pqr, type:'scatter', mode:'lines+markers',
         name:'Positive Quick Reserve', line:{{color:'{C["pqr"]}',width:2.5}},
         marker:{{size:6,color:'{C["pqr"]}'}},
         hovertemplate:'£%{{y:.2f}}/MW/hour<extra>PQR</extra>' }}
    ];
    var layout = {{
      hovermode:'x unified', font:{{family:'DM Sans'}},
      margin:{{t:10,r:20,b:40,l:0,pad:0}},
      legend:{{orientation:'h',x:0,xanchor:'left',y:1.02,yanchor:'bottom',font:{{size:12}}}},
      xaxis:{{tickfont:{{size:11}},gridcolor:'rgba(0,0,0,0)',zeroline:false}},
      yaxis:{{
        automargin:true, gridcolor:'{C["grid"]}', zeroline:false,
        showline:false, tickprefix:'£', fixedrange:true
      }},
      plot_bgcolor:'rgba(0,0,0,0)', paper_bgcolor:'rgba(0,0,0,0)'
    }};
    Plotly.newPlot('chart', data, layout, {{responsive:true,displayModeBar:false,staticPlot:false}});
    window.addEventListener('resize', function(){{ Plotly.Plots.resize('chart'); }});
"""
    return html_shell(
        "Quick Reserve – GB BESS Benchmark",
        header,
        "Clearing price (£/MW/hour)",
        script,
        "NESO",
        "Note: Monthly average Quick Reserve clearing prices",
    )


# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Build GB BESS Benchmark charts")
    today = date.today()
    last_month = today - relativedelta(months=1)
    parser.add_argument("--year", type=int, default=last_month.year)
    parser.add_argument("--month", type=int, default=last_month.month)
    parser.add_argument("--csv-dir", type=str, default=None,
                        help="Directory containing benchmark CSVs (default: ../monthly_csvs/YYYY-MM)")
    parser.add_argument("--output-dir", type=str, default=None,
                        help="Output directory (default: ./charts_YYYY-MM)")
    args = parser.parse_args()

    YEAR, MONTH = args.year, args.month
    cur_start = date(YEAR, MONTH, 1)
    cur_end = date(YEAR, MONTH, calendar.monthrange(YEAR, MONTH)[1])
    prev_start = cur_start - relativedelta(months=1)
    two_month_start = prev_start

    cur_month_name = cur_start.strftime("%B %Y")   # "February 2026"
    prev_month_name = prev_start.strftime("%B")     # "January"
    cur_short = cur_start.strftime("%b %Y")         # "Feb 2026"

    # Resolve CSV input directory
    if args.csv_dir:
        csv_dir = Path(args.csv_dir)
    else:
        csv_dir = Path(__file__).resolve().parent.parent / "monthly_csvs" / f"{YEAR}-{MONTH:02d}"
    if not csv_dir.is_dir():
        raise FileNotFoundError(f"CSV directory not found: {csv_dir}")

    def csv_file(name):
        p = csv_dir / f"{name}.csv"
        if not p.exists():
            raise FileNotFoundError(f"Required CSV not found: {p}")
        return p

    out_dir = Path(args.output_dir) if args.output_dir else Path(f"charts_{YEAR}-{MONTH:02d}")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Building charts for {cur_month_name}...")
    print(f"Reading CSVs from: {csv_dir.resolve()}")
    print(f"Output: {out_dir.resolve()}")

    builders = [
        ("gb-benchmark-1-revenue-stack.html",
         lambda: build_chart_1(csv_file("monthly_chart"), prev_month_name, cur_month_name)),
        ("gb-benchmark-2-waterfall.html",
         lambda: build_chart_2(csv_file("waterfall"), prev_month_name, cur_start.strftime("%B"))),
        ("gb-benchmark-3-monthly-spreads.html",
         lambda: build_chart_3(csv_file("monthly_spreads"), None)),
        ("gb-benchmark-4-wholesale-prices.html",
         lambda: build_chart_4(csv_file("wholesale_prices_pivot"), two_month_start, cur_end)),
        ("gb-benchmark-5-residual-demand.html",
         lambda: build_chart_5(csv_file("residual_demand"), prev_month_name, cur_start.strftime("%B"))),
        ("gb-benchmark-7-offer-prices.html",
         lambda: build_chart_7(csv_file("offers_full"), csv_file("bids_full"), cur_short)),
        ("gb-benchmark-8-fr-prices.html",
         lambda: build_chart_8(csv_file("fr_prices"))),
        ("gb-benchmark-9-quick-reserve.html",
         lambda: build_chart_9(csv_file("quick_reserve_prices"))),
    ]

    for filename, builder in builders:
        print(f"  Building {filename}...", end=" ", flush=True)
        html = builder()
        (out_dir / filename).write_text(html, encoding="utf-8")
        size_kb = len(html) / 1024
        print(f"({size_kb:.0f} KB)")

    print(f"\nDone! {len(builders)} charts written to {out_dir.resolve()}")


if __name__ == "__main__":
    main()
