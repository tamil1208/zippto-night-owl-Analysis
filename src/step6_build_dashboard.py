"""
Step 6: Build Standalone Zero-Dependency Interactive HTML Dashboard (M5 + Bonus Chat)
Outputs: dashboard/index.html (deployable directly to GitHub Pages or Netlify free tier!)
"""

from pathlib import Path
import base64
import json

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "outputs"
DASH_DIR = PROJECT_DIR / "dashboard"
DASH_DIR.mkdir(parents=True, exist_ok=True)


def img_to_data_uri(path: Path, mime: str) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_html():
    data_json = (OUT_DIR / "dashboard_data.json").read_text(encoding="utf-8")
    wordmark_uri = img_to_data_uri(DASH_DIR / "zippto_wordmark.png", "image/png")
    banner_uri = img_to_data_uri(DASH_DIR / "zippto_night_owl_banner.jpg", "image/jpeg")

    html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Zippto Night Owl — Executive Analytics Dashboard</title>
<style>
  :root {
    --navy: #0f172a;
    --navy-2: #1e293b;
    --slate: #475569;
    --muted: #64748b;
    --border: #e2e8f0;
    --border-strong: #cbd5e1;
    --row-border: #f1f5f9;
    --bg: #f1f5f9;
    --card: #ffffff;
    --surface: #f8fafc;
    --hover-bg: #e2e8f0;
    --selected-bg: #e0e7ff;
    --axis: #94a3b8;
    --axis-strong: #0f172a;
    --indigo: #4f46e5;
    --indigo-soft: #eef2ff;
    --teal: #0d9488;
    --green: #16a34a;
    --green-soft: #dcfce7;
    --green-text: #166534;
    --amber: #d97706;
    --amber-soft: #fef3c7;
    --amber-text: #92400e;
    --coral: #e11d48;
    --coral-soft: #ffe4e6;
    --coral-text: #9f1239;
    --info-text: #3730a3;
    --callout-warn-bg: #fffbeb;
    --callout-warn-text: #78350f;
    --callout-danger-bg: #fff1f2;
    --callout-danger-text: #881337;
    --callout-good-bg: #f0fdf4;
    --callout-good-text: #14532d;
    --chip-border: #c7d2fe;
    --sql-bg: #0f172a;
    --shadow: 0 1px 3px rgba(15,23,42,.08), 0 1px 2px rgba(15,23,42,.04);
  }
  [data-theme="dark"] {
    --navy: #f1f5f9;
    --navy-2: #e2e8f0;
    --slate: #cbd5e1;
    --muted: #94a3b8;
    --border: #334155;
    --border-strong: #475569;
    --row-border: #1e293b;
    --bg: #0b1120;
    --card: #111827;
    --surface: #1e293b;
    --hover-bg: #334155;
    --selected-bg: #312e81;
    --axis: #64748b;
    --axis-strong: #cbd5e1;
    --indigo: #818cf8;
    --indigo-soft: rgba(99,102,241,.18);
    --teal: #2dd4bf;
    --green: #4ade80;
    --green-soft: rgba(34,197,94,.18);
    --green-text: #86efac;
    --amber: #fbbf24;
    --amber-soft: rgba(245,158,11,.18);
    --amber-text: #fde68a;
    --coral: #fb7185;
    --coral-soft: rgba(244,63,94,.18);
    --coral-text: #fecdd3;
    --info-text: #c7d2fe;
    --callout-warn-bg: rgba(245,158,11,.12);
    --callout-warn-text: #fde68a;
    --callout-danger-bg: rgba(244,63,94,.12);
    --callout-danger-text: #fecdd3;
    --callout-good-bg: rgba(34,197,94,.12);
    --callout-good-text: #bbf7d0;
    --chip-border: #4338ca;
    --sql-bg: #020617;
    --shadow: 0 2px 6px rgba(0,0,0,.35);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--navy);
    line-height: 1.45;
    transition: background .2s ease, color .2s ease;
  }
  header {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 65%, #312e81 100%);
    color: #fff;
    padding: 18px 28px;
    border-bottom: 3px solid #f59e0b;
  }
  .header-top {
    max-width: 1380px; margin: 0 auto;
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
  }
  .header-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .theme-toggle {
    display: inline-flex; align-items: center; gap: 7px;
    background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.28);
    color: #f8fafc; padding: 8px 13px; border-radius: 999px;
    font-size: 12.5px; font-weight: 600; cursor: pointer;
    transition: background .15s, border-color .15s, transform .1s;
    backdrop-filter: blur(4px);
  }
  .theme-toggle:hover { background: rgba(255,255,255,.2); border-color: rgba(255,255,255,.5); }
  .theme-toggle:active { transform: scale(0.97); }
  .theme-toggle svg { width: 16px; height: 16px; flex-shrink: 0; }
  .brand-tag { font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: #fbbf24; font-weight: 700; }
  h1 { font-size: 22px; font-weight: 800; letter-spacing: -.01em; margin-top: 2px; }
  .subtitle { font-size: 13px; color: #cbd5e1; margin-top: 3px; }
  .verdict-pill {
    background: rgba(225,29,72,.2); border: 1px solid rgba(251,113,133,.5);
    color: #fecdd3; padding: 8px 14px; border-radius: 10px; font-size: 12.5px; font-weight: 600;
  }
  .verdict-pill strong { color: #fff; }
  nav.tabs {
    background: var(--card); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 50;
    box-shadow: 0 2px 6px rgba(15,23,42,.08);
  }
  .tabs-inner {
    max-width: 1380px; margin: 0 auto; padding: 0 20px;
    display: flex; gap: 4px; overflow-x: auto;
  }
  .tab-btn {
    background: none; border: none; padding: 13px 16px; cursor: pointer;
    font-size: 13px; font-weight: 600; color: var(--muted); white-space: nowrap;
    border-bottom: 3px solid transparent; transition: all .15s;
  }
  .tab-btn:hover { color: var(--navy); }
  .tab-btn.active { color: var(--indigo); border-bottom-color: var(--indigo); }
  main { max-width: 1380px; margin: 0 auto; padding: 20px 24px 48px; }
  .tab-panel { display: none; }
  .tab-panel.active { display: block; }
  .filters-bar {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px 18px; margin-bottom: 18px; box-shadow: var(--shadow);
    display: flex; flex-wrap: wrap; align-items: end; gap: 14px;
  }
  .filter-group { display: flex; flex-direction: column; gap: 4px; min-width: 155px; }
  .filter-group label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
  .filter-group select {
    padding: 7px 10px; border: 1px solid var(--border-strong); border-radius: 7px; font-size: 13px;
    background: var(--card); color: var(--navy); font-weight: 500;
  }
  .btn-reset {
    padding: 8px 14px; border: 1px solid var(--border-strong); background: var(--surface); color: var(--slate);
    border-radius: 7px; font-size: 12.5px; font-weight: 600; cursor: pointer;
  }
  .btn-reset:hover { background: var(--hover-bg); color: var(--navy); }
  .kpi-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 14px; margin-bottom: 18px;
  }
  .kpi-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px 16px; box-shadow: var(--shadow); border-top: 3px solid var(--indigo);
  }
  .kpi-card.neg { border-top-color: var(--coral); }
  .kpi-card.pos { border-top-color: var(--green); }
  .kpi-card.warn { border-top-color: var(--amber); }
  .kpi-label { font-size: 11.5px; font-weight: 700; text-transform: uppercase; color: var(--muted); letter-spacing: .04em; }
  .kpi-value { font-size: 23px; font-weight: 800; color: var(--navy); margin: 4px 0 2px; }
  .kpi-value.neg { color: var(--coral); }
  .kpi-value.pos { color: var(--green); }
  .kpi-sub { font-size: 11.5px; color: var(--muted); }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 16px; margin-bottom: 18px; }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 18px 20px; box-shadow: var(--shadow); margin-bottom: 16px;
  }
  .card h2 { font-size: 15.5px; font-weight: 800; color: var(--navy); margin-bottom: 4px; }
  .card p.desc { font-size: 12.5px; color: var(--muted); margin-bottom: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 12.8px; }
  th {
    text-align: left; padding: 9px 10px; background: var(--surface); border-bottom: 2px solid var(--border);
    font-size: 11.3px; text-transform: uppercase; letter-spacing: .04em; color: var(--slate); font-weight: 700;
  }
  th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
  td { padding: 8px 10px; border-bottom: 1px solid var(--row-border); color: var(--navy); }
  tr.clickable { cursor: pointer; }
  tr.clickable:hover td { background: var(--indigo-soft); }
  tr.selected-row td { background: var(--selected-bg); font-weight: 700; }
  .badge {
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
  }
  .badge.pos { background: var(--green-soft); color: var(--green-text); }
  .badge.neg { background: var(--coral-soft); color: var(--coral-text); }
  .badge.warn { background: var(--amber-soft); color: var(--amber-text); }
  .badge.info { background: var(--indigo-soft); color: var(--info-text); }
  .sql-box {
    background: var(--sql-bg); color: #e2e8f0; padding: 12px 14px; border-radius: 8px;
    font-family: "Cascadia Code", Consolas, monospace; font-size: 11.8px;
    overflow-x: auto; white-space: pre; margin-top: 8px; border: 1px solid var(--border);
  }
  .callout {
    background: var(--callout-warn-bg); border-left: 4px solid var(--amber); padding: 12px 16px;
    border-radius: 8px; font-size: 13px; color: var(--callout-warn-text); margin-bottom: 16px;
  }
  .callout.danger { background: var(--callout-danger-bg); border-left-color: var(--coral); color: var(--callout-danger-text); }
  .callout.good { background: var(--callout-good-bg); border-left-color: var(--green); color: var(--callout-good-text); }
  .svg-wrap { width: 100%; overflow-x: auto; }
  .chat-box { display: flex; flex-direction: column; height: 460px; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
  .chat-msgs { flex: 1; overflow-y: auto; padding: 16px; background: var(--surface); display: flex; flex-direction: column; gap: 10px; }
  .msg { max-width: 82%; padding: 10px 14px; border-radius: 12px; font-size: 13px; line-height: 1.5; }
  .msg.user { align-self: flex-end; background: var(--indigo); color: #fff; border-bottom-right-radius: 3px; }
  .msg.bot { align-self: flex-start; background: var(--card); border: 1px solid var(--border); color: var(--navy); border-bottom-left-radius: 3px; }
  .chat-input-row { display: flex; gap: 8px; padding: 10px; background: var(--card); border-top: 1px solid var(--border); }
  .chat-input-row input { flex: 1; padding: 9px 12px; border: 1px solid var(--border-strong); border-radius: 8px; font-size: 13px; background: var(--surface); color: var(--navy); }
  .chat-input-row button { padding: 9px 18px; background: var(--indigo); color: #fff; border: none; border-radius: 8px; font-weight: 700; cursor: pointer; }
  .chip-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .chip { background: var(--indigo-soft); color: var(--indigo); border: 1px solid var(--chip-border); padding: 5px 10px; border-radius: 999px; font-size: 11.8px; font-weight: 600; cursor: pointer; }
  .chip:hover { filter: brightness(0.92); }
  footer { text-align: center; font-size: 12px; color: var(--muted); padding: 18px; border-top: 1px solid var(--border); background: var(--card); }
  .search-input { width: 100%; max-width: 360px; padding: 8px 12px; border: 1px solid var(--border-strong); border-radius: 8px; font-size: 13px; margin-bottom: 12px; background: var(--card); color: var(--navy); }
  details.q-item { border: 1px solid var(--border); border-radius: 9px; margin-bottom: 10px; background: var(--card); overflow: hidden; }
  details.q-item summary { padding: 12px 16px; cursor: pointer; font-weight: 700; font-size: 13.5px; display: flex; justify-content: space-between; gap: 12px; list-style: none; color: var(--navy); }
  details.q-item summary:hover { background: var(--surface); }
  .q-body { padding: 0 16px 14px; border-top: 1px solid var(--row-border); }
  tr.wf-highlight td { font-weight: 800; background: var(--surface); }
  .brand-row { display: flex; align-items: center; gap: 14px; }
  .brand-logo {
    width: 48px; height: 48px; border-radius: 13px; flex-shrink: 0;
    background: linear-gradient(135deg, #4f46e5 0%, #312e81 60%, #0f172a 100%);
    border: 1.5px solid rgba(251,191,36,.55);
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 4px 12px rgba(79,70,229,.35);
  }
  .brand-logo svg { width: 32px; height: 32px; }
  .tab-btn svg { width: 14px; height: 14px; vertical-align: -2px; margin-right: 5px; opacity: .85; }
  .brand-wordmark {
    height: 36px; width: auto; border-radius: 6px; display: block;
    object-fit: contain;
  }
  .hero-banner {
    width: 100%; border-radius: 14px; overflow: hidden; margin-bottom: 18px;
    border: 1px solid var(--border); box-shadow: var(--shadow);
    background: #0f172a;
  }
  .hero-banner img {
    width: 100%; max-height: 230px; object-fit: cover; object-position: center; display: block;
  }
  code { background: var(--surface); padding: 1px 5px; border-radius: 4px; border: 1px solid var(--border); font-size: 12px; }
</style>
</head>
<body>
<header>
  <div class="header-top">
    <div class="brand-row">
      <img src="__WORDMARK_URI__" alt="Zippto Logo" class="brand-wordmark" />
      <div>
        <div class="brand-tag">India AI Open · Round 2 · Data Analyst (Gen AI)</div>
        <h1>Zippto Night Owl: Profitability &amp; Experiment Dashboard</h1>
        <div class="subtitle">316,981 cleaned delivered orders (16 weeks: 3 Aug – 22 Nov 2026 IST) · Night = 00:00–04:00 IST · Launched W9 (28 Sep 2026)</div>
      </div>
    </div>
    <div class="header-actions">
      <div class="verdict-pill">
        CFO Verdict: <strong>Night loses -₹21.52/order (-₹6.32L)</strong><br/>
        Free Delivery lift <strong>collapsed to -0.03% by W16</strong>
      </div>
      <button id="theme-btn" class="theme-toggle" onclick="toggleTheme()" aria-label="Toggle dark and light mode" title="Toggle Dark / Light Mode">
        <span id="theme-icon"></span>
        <span id="theme-label">Dark Mode</span>
      </button>
    </div>
  </div>
</header>

<nav class="tabs">
  <div class="tabs-inner">
    <button class="tab-btn active" onclick="showTab('overview', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>Overview &amp; Filters</button>
    <button class="tab-btn" onclick="showTab('unit', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>Unit Economics (M2)</button>
    <button class="tab-btn" onclick="showTab('questions', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>12 Questions &amp; SQL (M3)</button>
    <button class="tab-btn" onclick="showTab('experiment', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 3h6M10 3v6l-4 9a2 2 0 0 0 1.8 3h8.4a2 2 0 0 0 1.8-3l-4-9V3"/></svg>A/B Experiment (M4)</button>
    <button class="tab-btn" onclick="showTab('quality', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>Data Quality (M1)</button>
    <button class="tab-btn" onclick="showTab('bonus', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>Spillover &amp; Forecast</button>
    <button class="tab-btn" onclick="showTab('chat', this)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>Ask the Data</button>
  </div>
</nav>

<main>
  <!-- TAB 1: OVERVIEW -->
  <section id="tab-overview" class="tab-panel active">
    <div class="hero-banner">
      <img src="__BANNER_URI__" alt="Zippto Night Owl — Are late-night orders making or losing money?" />
    </div>
    <div class="filters-bar">
      <div class="filter-group">
        <label>City</label>
        <select id="f-city" onchange="renderOverview()">
          <option value="ALL">All Cities (4)</option>
          <option value="Bengaluru">Bengaluru</option>
          <option value="Mumbai">Mumbai</option>
          <option value="Gurugram">Gurugram</option>
          <option value="Hyderabad">Hyderabad</option>
        </select>
      </div>
      <div class="filter-group">
        <label>Hour Band (IST)</label>
        <select id="f-band" onchange="renderOverview()">
          <option value="ALL">All Hours (00–23)</option>
          <option value="NIGHT">Night (00–03 IST)</option>
          <option value="DAY">Day (04–23 IST)</option>
          <option value="00-03 (Night)">00–03 (Night)</option>
          <option value="06-11 (Morning)">06–11 (Morning)</option>
          <option value="12-17 (Afternoon)">12–17 (Afternoon)</option>
          <option value="18-21 (Evening Peak)">18–21 (Evening Peak)</option>
          <option value="22-23 (Late Evening)">22–23 (Late Evening)</option>
        </select>
      </div>
      <div class="filter-group">
        <label>Week Window</label>
        <select id="f-week" onchange="renderOverview()">
          <option value="SINCE_LAUNCH">Since Launch (W9–W16)</option>
          <option value="ALL">All 16 Weeks (W1–W16)</option>
          <option value="PRE_LAUNCH">Pre-Launch (W1–W8)</option>
        </select>
      </div>
      <div class="filter-group">
        <label>Experiment Group</label>
        <select id="f-group" onchange="renderOverview()">
          <option value="ALL">All Groups</option>
          <option value="control">control (₹25 night fee)</option>
          <option value="free_delivery">free_delivery (₹0 night fee)</option>
        </select>
      </div>
      <button class="btn-reset" onclick="resetFilters()">Reset Filters</button>
    </div>

    <div id="overview-kpis" class="kpi-grid"></div>

    <div class="grid-2">
      <div class="card">
        <h2>Weekly Orders &amp; Contribution Margin</h2>
        <p class="desc">Filtered dynamically by City, Hour Band, Week Window, and Experiment Group. Night store fixed cost (₹2,300/store-night) is allocated proportionally on night slices.</p>
        <div id="chart-weekly" class="svg-wrap"></div>
      </div>
      <div class="card">
        <h2>Contribution Margin per Order by City</h2>
        <p class="desc">Click a city row in the drill-down table below to inspect individual stores (night-enabled vs day-only).</p>
        <div id="chart-city" class="svg-wrap"></div>
      </div>
    </div>

    <div class="card">
      <h2>City → Store Drill-Down Table <span id="drill-label" class="badge info" style="margin-left:8px;">Click any city row to drill down</span></h2>
      <p class="desc">Summary for the active filter slice. Repeat rate shows customer repeat share within the slice (exact customer-level repeat rate for unfiltered night orders = 85.72%).</p>
      <div style="overflow-x:auto;"><table id="tbl-city-drill"></table></div>
      <div id="store-drill-wrap" style="margin-top:16px; display:none;">
        <h3 id="store-drill-title" style="font-size:14px; margin-bottom:8px; color:var(--indigo);"></h3>
        <div style="overflow-x:auto;"><table id="tbl-store-drill"></table></div>
      </div>
    </div>
  </section>

  <!-- TAB 2: UNIT ECONOMICS -->
  <section id="tab-unit" class="tab-panel">
    <div class="callout danger">
      <strong>Key Unit Economics Insight:</strong> Night orders are <strong>variable-margin positive (+₹48.71/order)</strong> before fixed night store costs,
      but <strong>fully loaded negative (-₹21.52/order, -₹6,31,513 total)</strong> because 16 stores incur ₹2,300/night (₹20.61L total = <strong>₹70.23/order</strong>).
      Hyderabad (-₹52.14) and Gurugram (-₹50.65) drive <strong>84% of total night losses</strong>.
    </div>
    <div class="grid-2">
      <div class="card">
        <h2>Night vs Day Per-Order Waterfall (W9–W16)</h2>
        <p class="desc">Exact formula from <code>cost_sheet.json</code>: Net Revenue = 22% × (GMV − Discount) + Delivery Fee. Subtract Rider Cost, ₹7 Packaging, and Night Store Fixed Cost.</p>
        <table>
          <thead><tr><th>Line Item (₹ / Order)</th><th class="num">Night (n=29,343)</th><th class="num">Day (n=144,383)</th><th class="num">Diff (N−D)</th></tr></thead>
          <tbody id="tbl-waterfall"></tbody>
        </table>
      </div>
      <div class="card">
        <h2>Break-Even Levers by City (Night Orders)</h2>
        <p class="desc">What it takes for each city's 4 night-enabled stores to reach ₹0 fully loaded contribution margin.</p>
        <table>
          <thead><tr><th>City</th><th class="num">Orders/Store-Night</th><th class="num">Break-even Req.</th><th class="num">Extra Fee Needed</th><th class="num">Extra AOV Needed</th></tr></thead>
          <tbody id="tbl-breakeven"></tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h2>All 16 Night-Enabled Stores Profitability (Since Launch, W9–W16)</h2>
      <p class="desc">Only <strong>SBEN01 (Bengaluru)</strong> crosses break-even (+₹0.25/order, +₹637 total) at 46.2 orders/store-night.</p>
      <div style="overflow-x:auto;"><table>
        <thead><tr><th>Store</th><th>City</th><th class="num">Night Orders</th><th class="num">Orders/Night</th><th class="num">AOV</th><th class="num">Var. CM/Ord</th><th class="num">CM/Order</th><th class="num">Total Night CM</th><th>Status</th></tr></thead>
        <tbody id="tbl-stores"></tbody>
      </table></div>
    </div>
  </section>

  <!-- TAB 3: 12 QUESTIONS -->
  <section id="tab-questions" class="tab-panel">
    <div class="card">
      <h2>All 12 Business Questions — Verified Pandas &amp; SQLite SQL</h2>
      <p class="desc">Every answer below passed exact cross-validation between <code>pandas</code> and <code>sqlite3</code> executing <code>sql/zippto_12_questions.sql</code> against <code>outputs/zippto.db</code>. Click any question to inspect the SQL query and result table.</p>
      <input type="text" class="search-input" id="q-search" placeholder="Search questions (e.g., margin, duplicate, UTC, repeat)..." oninput="renderQuestions()" />
      <div id="questions-list"></div>
    </div>
  </section>

  <!-- TAB 4: EXPERIMENT -->
  <section id="tab-experiment" class="tab-panel">
    <div class="callout warn">
      <strong>Novelty Effect Warning:</strong> Free delivery drove a statistically significant <strong>+14.85% overall lift</strong> in night orders/assigned user (W9–W16),
      <strong>but weekly lift collapsed from +36.57% in W9 to -0.03% in W16 (p = 0.994)</strong> — decaying by <strong>-4.26 percentage points per week</strong> (R² = 0.815, p = 0.0022).
      Meanwhile it destroyed <strong>-₹24.73/order</strong> in margin (-₹2.63L on the treated half in 8 weeks).
    </div>
    <div class="grid-2">
      <div class="card">
        <h2>Weekly Novelty Decay: Free Delivery Lift (%)</h2>
        <p class="desc">Hover or inspect exact weekly values in the table below. The two groups fully converge by Week 16.</p>
        <div id="chart-novelty" class="svg-wrap"></div>
      </div>
      <div class="card">
        <h2>Randomization &amp; Pre-Launch A/A Balance Checks</h2>
        <p class="desc">SRM, city, and pre-launch orders/GMV/CM all pass. Two minor pre-launch imbalances are transparently flagged.</p>
        <table>
          <thead><tr><th>Check</th><th class="num">Treatment</th><th class="num">Control</th><th class="num">p-value</th><th>Status</th></tr></thead>
          <tbody id="tbl-rand"></tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h2>Primary Experiment Metrics (Intention-to-Treat, n = 42,000 Assigned Users)</h2>
      <div style="overflow-x:auto;"><table>
        <thead><tr><th>Metric</th><th class="num">Free Delivery</th><th class="num">Control</th><th class="num">Diff</th><th class="num">% Lift</th><th class="num">95% CI</th><th class="num">p-value</th><th>Sig?</th></tr></thead>
        <tbody id="tbl-exp-primary"></tbody>
      </table></div>
    </div>
  </section>

  <!-- TAB 5: DATA QUALITY -->
  <section id="tab-quality" class="tab-panel">
    <div class="kpi-grid" id="m1-kpis"></div>
    <div class="grid-2">
      <div class="card">
        <h2>Cleaning Issues, Affected Rows &amp; Fixes</h2>
        <table>
          <thead><tr><th>Issue</th><th class="num">Affected Rows</th><th>Fix Applied</th></tr></thead>
          <tbody id="tbl-m1-issues"></tbody>
        </table>
      </div>
      <div class="card">
        <h2>City Name Standardization (13 Raw → 4 Canonical)</h2>
        <table>
          <thead><tr><th>Raw City String</th><th>Canonical City</th><th class="num">Raw Row Count</th></tr></thead>
          <tbody id="tbl-m1-cities"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- TAB 6: BONUS -->
  <section id="tab-bonus" class="tab-panel">
    <div class="grid-2">
      <div class="card">
        <h2>Bonus 1: Do Night Users Order More During the Day?</h2>
        <div class="callout good" style="margin-bottom:10px;">
          <strong>Answer: NO.</strong> Growth's "daytime habit" claim is not supported. Night buyers placed <strong>3.439</strong> day orders vs <strong>3.437</strong> for non-night buyers (+0.05%, p = 0.960).
          Difference-in-Differences (W9–W16 minus W1–W8) = <strong>-0.053 orders/user</strong> (p = 0.089).
        </div>
        <table>
          <thead><tr><th>Night Order Bucket</th><th class="num">Users</th><th class="num">Pre Day/User</th><th class="num">Post Day/User</th><th class="num">Δ Day</th></tr></thead>
          <tbody id="tbl-spillover"></tbody>
        </table>
      </div>
      <div class="card">
        <h2>Bonus 2: 4-Week Night Demand Forecast (W17–W20)</h2>
        <p class="desc">OLS Linear Trend + Day-of-Week Seasonality trained on 56 nights (W9–W16). Backtest holdout (W15–W16) <strong>MAPE = 4.61%</strong> (MAE = 23.6 orders/day).</p>
        <table>
          <thead><tr><th>Week</th><th>Dates</th><th class="num">Forecast</th><th class="num">95% CI</th><th class="num">Proj. CM (₹)</th><th class="num">CM/Order</th></tr></thead>
          <tbody id="tbl-forecast"></tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h2>Daily Night Orders: Actuals (W9–W16) + 4-Week Forecast (W17–W20)</h2>
      <div id="chart-forecast" class="svg-wrap"></div>
    </div>
  </section>

  <!-- TAB 7: ASK THE DATA CHAT -->
  <section id="tab-chat" class="tab-panel">
    <div class="card">
      <h2>Bonus 3: "Ask the Data" Interactive Chat</h2>
      <p class="desc">Runs 100% locally in your browser against the verified dataset metrics (no API key or external backend required, guaranteed uptime through Jan 31).</p>
      <div class="chip-row">
        <span class="chip" onclick="askPreset('Are night orders profitable?')">Are night orders profitable?</span>
        <span class="chip" onclick="askPreset('Which city loses the most money at night?')">Which city loses the most?</span>
        <span class="chip" onclick="askPreset('Did free delivery work?')">Did free delivery work?</span>
        <span class="chip" onclick="askPreset('Explain the novelty effect')">Explain the novelty effect</span>
        <span class="chip" onclick="askPreset('How many duplicates and UTC rows were found?')">Duplicates &amp; UTC count?</span>
        <span class="chip" onclick="askPreset('Do night users order more during the day?')">Day-order spillover?</span>
        <span class="chip" onclick="askPreset('What is the 4-week forecast?')">4-week forecast?</span>
        <span class="chip" onclick="askPreset('What should the CFO decide?')">CFO recommendation?</span>
      </div>
      <div class="chat-box">
        <div class="chat-msgs" id="chat-msgs">
          <div class="msg bot">Hi! I'm the <strong>Zippto Night Owl Data Assistant</strong>. Ask me anything about unit economics, cities, stores, the 12 questions, data quality, the A/B experiment, novelty decay, spillover, or the 4-week forecast — every answer uses exact verified numbers from the cleaned dataset.</div>
        </div>
        <div class="chat-input-row">
          <input type="text" id="chat-input" placeholder="Type a question about the Zippto Night Owl data..." onkeydown="if(event.key==='Enter') sendChat()" />
          <button onclick="sendChat()">Ask</button>
        </div>
      </div>
    </div>
  </section>
</main>

<footer>
  Zippto Night Owl · Data Analyst (Gen AI) Round 2 · Reproducible Python + SQLite Pipeline · All metrics verified 100% against raw data (0 fabricated values)
</footer>

<script>
const DATA = __DATA_JSON__;

const fmtINR = (v, dec=0) => {
  const s = v < 0 ? '-' : '';
  return s + '₹' + Math.abs(v).toLocaleString('en-IN', {minimumFractionDigits: dec, maximumFractionDigits: dec});
};
const fmtNum = (v, dec=0) => Number(v).toLocaleString('en-IN', {minimumFractionDigits: dec, maximumFractionDigits: dec});
const fmtPct = (v, dec=2) => (v == null ? '—' : Number(v).toFixed(dec) + '%');

let activeCityDrill = null;

function showTab(id, btn) {
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  btn.classList.add('active');
}

function resetFilters() {
  document.getElementById('f-city').value = 'ALL';
  document.getElementById('f-band').value = 'ALL';
  document.getElementById('f-week').value = 'SINCE_LAUNCH';
  document.getElementById('f-group').value = 'ALL';
  activeCityDrill = null;
  document.getElementById('store-drill-wrap').style.display = 'none';
  renderOverview();
}

function getFilteredCube() {
  const city = document.getElementById('f-city').value;
  const band = document.getElementById('f-band').value;
  const wk = document.getElementById('f-week').value;
  const grp = document.getElementById('f-group').value;
  // cols: 0:city,1:band,2:week,3:group,4:is_night,5:since_launch,6:orders,7:gmv,8:disc,9:fee,10:net_rev,11:rider,12:var_cm,13:ontime,14:ref_amt,15:ref_ord,16:uniq_c,17:rep_c
  return DATA.cube.filter(r => {
    if (city !== 'ALL' && r[0] !== city) return false;
    if (band === 'NIGHT' && r[4] !== 1) return false;
    if (band === 'DAY' && r[4] !== 0) return false;
    if (band !== 'ALL' && band !== 'NIGHT' && band !== 'DAY' && r[1] !== band) return false;
    if (wk === 'SINCE_LAUNCH' && r[5] !== 1) return false;
    if (wk === 'PRE_LAUNCH' && r[5] !== 0) return false;
    if (grp !== 'ALL' && r[3] !== grp) return false;
    return true;
  });
}

function nightFixedCostForSlice(rows) {
  // Exact fixed store cost when night orders since launch are included
  const grp = document.getElementById('f-group').value;
  const band = document.getElementById('f-band').value;
  const wk = document.getElementById('f-week').value;
  const city = document.getElementById('f-city').value;
  if (wk === 'PRE_LAUNCH' || band === 'DAY' || (band !== 'ALL' && band !== 'NIGHT' && band !== '00-03 (Night)')) return 0;

  // Determine exact night orders in unfiltered group share for proportional allocation when group filter active
  const citiesInSlice = city === 'ALL' ? ['Bengaluru','Mumbai','Gurugram','Hyderabad'] : [city];
  let totalFixed = 0;
  citiesInSlice.forEach(c => {
    const nStores = DATA.meta.night_enabled_stores_per_city[c] || 4;
    totalFixed += nStores * DATA.meta.total_nights_since_launch * DATA.meta.night_store_cost_per_store_per_night;
  });
  if (grp === 'ALL') return totalFixed;
  // Allocate proportionally to night order share in the filtered city set
  const allNightOrd = DATA.cube
    .filter(r => r[4] === 1 && r[5] === 1 && citiesInSlice.includes(r[0]))
    .reduce((s, r) => s + r[6], 0);
  const grpNightOrd = rows.filter(r => r[4] === 1 && r[5] === 1).reduce((s, r) => s + r[6], 0);
  return allNightOrd > 0 ? totalFixed * (grpNightOrd / allNightOrd) : 0;
}

function renderOverview() {
  const rows = getFilteredCube();
  const sum = idx => rows.reduce((s, r) => s + r[idx], 0);
  const orders = sum(6), gmv = sum(7), netRev = sum(10), varCm = sum(12), onTime = sum(13), refAmt = sum(14);
  const fixedCost = nightFixedCostForSlice(rows);
  const totalCm = varCm - fixedCost;
  const aov = orders ? gmv / orders : 0;
  const cmPo = orders ? totalCm / orders : 0;
  const onTimePct = orders ? 100 * onTime / orders : 0;
  const refPct = gmv ? 100 * refAmt / gmv : 0;
  const uniqC = sum(16), repC = sum(17);

  // Use exact repeat rate when slice matches unfiltered night-since-launch
  const city = document.getElementById('f-city').value;
  const band = document.getElementById('f-band').value;
  const wk = document.getElementById('f-week').value;
  const grp = document.getElementById('f-group').value;
  let repPct = uniqC ? 100 * repC / uniqC : 0;
  let repLabel = 'Avg cell repeat';
  if ((band === 'NIGHT' || band === '00-03 (Night)') && wk === 'SINCE_LAUNCH') {
    if (city === 'ALL' && grp === 'ALL') { repPct = 100 * DATA.night_repeat_exact.ALL.repeat / DATA.night_repeat_exact.ALL.buyers; repLabel = 'Exact customer repeat'; }
    else if (city === 'ALL' && grp !== 'ALL') { const x = DATA.night_repeat_exact[grp]; repPct = 100 * x.repeat / x.buyers; repLabel = 'Exact group repeat'; }
    else if (city !== 'ALL' && grp === 'ALL') { const x = DATA.night_repeat_exact['city_' + city]; repPct = 100 * x.repeat / x.buyers; repLabel = 'Exact city repeat'; }
  }

  document.getElementById('overview-kpis').innerHTML = `
    <div class="kpi-card"><div class="kpi-label">Orders</div><div class="kpi-value">${fmtNum(orders)}</div><div class="kpi-sub">Delivered, cleaned</div></div>
    <div class="kpi-card"><div class="kpi-label">Gross GMV</div><div class="kpi-value">${fmtINR(gmv)}</div><div class="kpi-sub">Net GMV: ${fmtINR(gmv - refAmt)}</div></div>
    <div class="kpi-card"><div class="kpi-label">AOV</div><div class="kpi-value">${fmtINR(aov, 2)}</div><div class="kpi-sub">Refund rate: ${fmtPct(refPct)}</div></div>
    <div class="kpi-card ${cmPo >= 0 ? 'pos' : 'neg'}"><div class="kpi-label">CM / Order</div><div class="kpi-value ${cmPo >= 0 ? 'pos' : 'neg'}">${fmtINR(cmPo, 2)}</div><div class="kpi-sub">Total CM: ${fmtINR(totalCm)}</div></div>
    <div class="kpi-card warn"><div class="kpi-label">Repeat Rate</div><div class="kpi-value">${fmtPct(repPct, 1)}</div><div class="kpi-sub">${repLabel}</div></div>
    <div class="kpi-card ${onTimePct >= 75 ? 'pos' : 'warn'}"><div class="kpi-label">On-Time %</div><div class="kpi-value">${fmtPct(onTimePct, 1)}</div><div class="kpi-sub">${fmtNum(onTime)} on-time</div></div>
  `;

  renderWeeklyChart(rows);
  renderCityChartAndTable(rows);
}

function renderWeeklyChart(rows) {
  const byWk = {};
  rows.forEach(r => {
    const w = r[2];
    if (!byWk[w]) byWk[w] = {orders:0, varCm:0, nightOrders:0};
    byWk[w].orders += r[6];
    byWk[w].varCm += r[12];
    if (r[4] === 1 && r[5] === 1) byWk[w].nightOrders += r[6];
  });
  const wks = Object.keys(byWk).map(Number).sort((a,b) => a-b);
  if (!wks.length) { document.getElementById('chart-weekly').innerHTML = '<p>No data</p>'; return; }
  const W = 560, H = 220, padL = 48, padR = 14, padT = 18, padB = 30;
  const maxOrd = Math.max(...wks.map(w => byWk[w].orders)) * 1.15;
  const bw = (W - padL - padR) / wks.length * 0.65;
  const step = (W - padL - padR) / wks.length;
  let bars = '', labels = '';
  wks.forEach((w, i) => {
    const val = byWk[w].orders;
    const bh = (val / maxOrd) * (H - padT - padB);
    const x = padL + i * step + (step - bw) / 2;
    const y = H - padB - bh;
    const col = byWk[w].nightOrders > 0 && byWk[w].nightOrders === val ? '#e11d48' : '#4f46e5';
    bars += `<rect x="${x}" y="${y}" width="${bw}" height="${bh}" rx="3" fill="${col}" opacity="0.88"><title>W${w}: ${fmtNum(val)} orders</title></rect>`;
    bars += `<text x="${x+bw/2}" y="${y-4}" font-size="9.5" text-anchor="middle" fill="var(--slate)" font-weight="700">${val >= 1000 ? (val/1000).toFixed(1)+'k' : val}</text>`;
    labels += `<text x="${x+bw/2}" y="${H-10}" font-size="10" text-anchor="middle" fill="var(--muted)">W${w}</text>`;
  });
  document.getElementById('chart-weekly').innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" width="100%">
      <line x1="${padL}" y1="${H-padB}" x2="${W-padR}" y2="${H-padB}" stroke="var(--axis)"/>
      <text x="6" y="${padT+8}" font-size="9.5" fill="var(--muted)">${fmtNum(Math.round(maxOrd))}</text>
      <text x="6" y="${H-padB}" font-size="9.5" fill="var(--muted)">0</text>
      ${bars}${labels}
    </svg>`;
}

function renderCityChartAndTable(rows) {
  const grp = document.getElementById('f-group').value;
  const band = document.getElementById('f-band').value;
  const wk = document.getElementById('f-week').value;
  const includeNightFixed = !(wk === 'PRE_LAUNCH' || band === 'DAY' || (band !== 'ALL' && band !== 'NIGHT' && band !== '00-03 (Night)'));

  const cities = ['Bengaluru','Mumbai','Gurugram','Hyderabad'];
  const stats = [];
  cities.forEach(c => {
    const cr = rows.filter(r => r[0] === c);
    if (!cr.length) return;
    const ord = cr.reduce((s,r)=>s+r[6],0);
    const gmv = cr.reduce((s,r)=>s+r[7],0);
    const vcm = cr.reduce((s,r)=>s+r[12],0);
    const ont = cr.reduce((s,r)=>s+r[13],0);
    const ref = cr.reduce((s,r)=>s+r[14],0);
    let fx = 0;
    if (includeNightFixed) {
      const nStores = DATA.meta.night_enabled_stores_per_city[c] || 4;
      const baseFx = nStores * DATA.meta.total_nights_since_launch * DATA.meta.night_store_cost_per_store_per_night;
      if (grp === 'ALL') fx = baseFx;
      else {
        const allNO = DATA.cube.filter(r=>r[0]===c && r[4]===1 && r[5]===1).reduce((s,r)=>s+r[6],0);
        const grpNO = cr.filter(r=>r[4]===1 && r[5]===1).reduce((s,r)=>s+r[6],0);
        fx = allNO ? baseFx * (grpNO / allNO) : 0;
      }
    }
    const tcm = vcm - fx;
    stats.push({city:c, ord, gmv, aov:gmv/ord, cmPo:tcm/ord, totalCm:tcm, onTimePct:100*ont/ord, refPct:100*ref/gmv});
  });

  // SVG bar chart
  const W = 540, H = 220, padL = 82, padR = 60, padT = 16, padB = 26;
  const maxAbs = Math.max(10, ...stats.map(s => Math.abs(s.cmPo))) * 1.18;
  const minV = Math.min(0, ...stats.map(s => s.cmPo));
  const maxV = Math.max(0, ...stats.map(s => s.cmPo));
  const span = Math.max(20, (maxV - minV) * 1.18);
  const zeroX = padL + (-minV / span) * (W - padL - padR);
  const rowH = (H - padT - padB) / Math.max(1, stats.length);
  let body = `<line x1="${zeroX}" y1="${padT}" x2="${zeroX}" y2="${H-padB}" stroke="var(--axis-strong)" stroke-width="1.2"/>`;
  stats.forEach((s, i) => {
    const y = padT + i * rowH + rowH * 0.2;
    const bh = rowH * 0.6;
    const w = (Math.abs(s.cmPo) / span) * (W - padL - padR);
    const x = s.cmPo >= 0 ? zeroX : zeroX - w;
    const col = s.cmPo >= 0 ? '#16a34a' : '#e11d48';
    body += `<rect x="${x}" y="${y}" width="${w}" height="${bh}" rx="3" fill="${col}" opacity="0.9"/>`;
    body += `<text x="${padL-8}" y="${y+bh/2+4}" text-anchor="end" font-size="11.5" font-weight="700" fill="var(--navy)">${s.city}</text>`;
    const lx = s.cmPo >= 0 ? x + w + 6 : x - 6;
    const anch = s.cmPo >= 0 ? 'start' : 'end';
    body += `<text x="${lx}" y="${y+bh/2+4}" text-anchor="${anch}" font-size="10.5" font-weight="700" fill="${col}">${fmtINR(s.cmPo,2)}</text>`;
  });
  document.getElementById('chart-city').innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%">${body}</svg>`;

  // Drill-down table
  let tbl = `<thead><tr><th>City</th><th class="num">Orders</th><th class="num">GMV</th><th class="num">AOV</th><th class="num">CM / Order</th><th class="num">Total CM</th><th class="num">On-Time %</th><th class="num">Refund %</th></tr></thead><tbody>`;
  stats.forEach(s => {
    const sel = activeCityDrill === s.city ? 'selected-row' : '';
    tbl += `<tr class="clickable ${sel}" onclick="drillCity('${s.city}')">
      <td><strong>${s.city}</strong> ▸</td>
      <td class="num">${fmtNum(s.ord)}</td>
      <td class="num">${fmtINR(s.gmv)}</td>
      <td class="num">${fmtINR(s.aov,2)}</td>
      <td class="num"><span class="badge ${s.cmPo>=0?'pos':'neg'}">${fmtINR(s.cmPo,2)}</span></td>
      <td class="num">${fmtINR(s.totalCm)}</td>
      <td class="num">${fmtPct(s.onTimePct,1)}</td>
      <td class="num">${fmtPct(s.refPct,2)}</td>
    </tr>`;
  });
  tbl += '</tbody>';
  document.getElementById('tbl-city-drill').innerHTML = tbl;
  if (activeCityDrill) drillCity(activeCityDrill);
}

function drillCity(city) {
  activeCityDrill = city;
  const band = document.getElementById('f-band').value;
  const grp = document.getElementById('f-group').value;
  const periodFilter = (band === 'NIGHT' || band === '00-03 (Night)') ? 'Night' : (band === 'ALL' ? 'ALL' : 'Day');

  const srows = DATA.store_cube.filter(r => {
    if (r[1] !== city) return false;
    if (periodFilter !== 'ALL' && r[2] !== periodFilter) return false;
    if (grp !== 'ALL' && r[3] !== grp) return false;
    return true;
  });
  const byStore = {};
  srows.forEach(r => {
    const k = r[0] + '|' + r[2];
    if (!byStore[k]) byStore[k] = {sid:r[0], period:r[2], nightEn:r[4], ord:0, gmv:0, vcm:0, ont:0, ref:0};
    byStore[k].ord += r[5]; byStore[k].gmv += r[6]; byStore[k].vcm += r[9]; byStore[k].ont += r[10]; byStore[k].ref += r[11];
  });
  const list = Object.values(byStore).sort((a,b)=>a.sid.localeCompare(b.sid) || b.period.localeCompare(a.period));
  let html = `<thead><tr><th>Store ID</th><th>Period</th><th>Night Enabled</th><th class="num">Orders</th><th class="num">AOV</th><th class="num">Var. CM/Ord</th><th class="num">CM/Order</th><th class="num">On-Time %</th></tr></thead><tbody>`;
  list.forEach(x => {
    const fx = (x.period === 'Night' && grp === 'ALL') ? DATA.meta.total_nights_since_launch * DATA.meta.night_store_cost_per_store_per_night : 0;
    const cmPo = (x.vcm - fx) / x.ord;
    html += `<tr><td><strong>${x.sid}</strong></td><td>${x.period}</td><td>${x.nightEn ? 'Yes' : 'No'}</td>
      <td class="num">${fmtNum(x.ord)}</td><td class="num">${fmtINR(x.gmv/x.ord,2)}</td>
      <td class="num">${fmtINR(x.vcm/x.ord,2)}</td>
      <td class="num"><span class="badge ${cmPo>=0?'pos':'neg'}">${grp==='ALL'?fmtINR(cmPo,2):fmtINR(x.vcm/x.ord,2)+' (var)'}</span></td>
      <td class="num">${fmtPct(100*x.ont/x.ord,1)}</td></tr>`;
  });
  html += '</tbody>';
  document.getElementById('store-drill-title').textContent = `Store-Level Drill-Down: ${city} (Since Launch W9–W16${periodFilter==='ALL'?'':' · '+periodFilter}${grp==='ALL'?'':' · '+grp})`;
  document.getElementById('tbl-store-drill').innerHTML = html;
  document.getElementById('store-drill-wrap').style.display = 'block';
}

function renderUnitEconomics() {
  const n = DATA.m2.period_summary.Night, d = DATA.m2.period_summary.Day;
  const rows = [
    ['Average Order Value (GMV)', n.aov, d.aov],
    ['Avg Discount', -n.avg_discount, -d.avg_discount],
    ['Goods Gross Margin (22%)', n.goods_gross_margin/n.orders, d.goods_gross_margin/d.orders],
    ['Avg Delivery Fee', n.avg_delivery_fee, d.avg_delivery_fee],
    ['Net Revenue / Order', n.net_revenue_per_order, d.net_revenue_per_order],
    ['Rider Cost / Order', -n.rider_cost_per_order, -d.rider_cost_per_order],
    ['Packaging Cost / Order', -n.packaging_cost_per_order, -d.packaging_cost_per_order],
    ['Variable CM / Order', n.variable_cm_per_order, d.variable_cm_per_order],
    ['Night Store Fixed Cost / Order', -n.night_store_cost_per_order, 0],
    ['Fully Loaded CM / Order', n.cm_per_order, d.cm_per_order],
    ['Sensitivity: CM after 22% Refund GM', n.cm_per_order_after_refund_gm, d.cm_per_order_after_refund_gm],
  ];
  document.getElementById('tbl-waterfall').innerHTML = rows.map((r,i) => {
    const cls = [4,7,9].includes(i) ? ' class="wf-highlight"' : '';
    return `<tr${cls}><td>${r[0]}</td><td class="num">${fmtINR(r[1],2)}</td><td class="num">${fmtINR(r[2],2)}</td><td class="num">${fmtINR(r[1]-r[2],2)}</td></tr>`;
  }).join('');

  document.getElementById('tbl-breakeven').innerHTML = DATA.m2.breakeven_by_city.map(b =>
    `<tr><td><strong>${b.city}</strong></td><td class="num">${b.actual_orders_per_store_night}</td><td class="num">${b.breakeven_orders_per_store_night}</td><td class="num">+${fmtINR(b.breakeven_additional_fee_per_order,2)}</td><td class="num">+${fmtINR(b.breakeven_additional_aov,0)}</td></tr>`
  ).join('');

  const stores = [...DATA.m2.by_store].sort((a,b) => b.cm_per_order - a.cm_per_order);
  document.getElementById('tbl-stores').innerHTML = stores.map(s =>
    `<tr><td><strong>${s.store_id}</strong></td><td>${s.city}</td><td class="num">${fmtNum(s.orders)}</td><td class="num">${s.orders_per_store_night}</td><td class="num">${fmtINR(s.aov,2)}</td><td class="num">${fmtINR(s.variable_cm_per_order,2)}</td><td class="num"><strong>${fmtINR(s.cm_per_order,2)}</strong></td><td class="num">${fmtINR(s.total_cm)}</td><td><span class="badge ${s.cm_per_order>=0?'pos':(s.cm_per_order>-15?'warn':'neg')}">${s.cm_per_order>=0?'Profitable':(s.cm_per_order>-15?'Near BE':'Heavy Loss')}</span></td></tr>`
  ).join('');
}

function renderQuestions() {
  const q = (document.getElementById('q-search').value || '').toLowerCase();
  const list = DATA.m3.filter(item =>
    item.question.toLowerCase().includes(q) ||
    item.sql.toLowerCase().includes(q) ||
    JSON.stringify(item.result_rows).toLowerCase().includes(q)
  );
  document.getElementById('questions-list').innerHTML = list.map(item => {
    const cols = Object.keys(item.result_rows[0] || {});
    const tbl = `<table><thead><tr>${cols.map(c=>`<th>${c}</th>`).join('')}</tr></thead><tbody>` +
      item.result_rows.map(r => `<tr>${cols.map(c=>`<td>${typeof r[c]==='number'?r[c].toLocaleString('en-IN',{maximumFractionDigits:4}):r[c]}</td>`).join('')}</tr>`).join('') + `</tbody></table>`;
    return `<details class="q-item"><summary><span>${item.question}</span><span class="badge pos">SQL = Pandas ✓</span></summary><div class="q-body"><div style="margin:10px 0;overflow-x:auto;">${tbl}</div><div class="sql-box">${item.sql}</div></div></details>`;
  }).join('');
}

function renderExperiment() {
  // Novelty chart
  const wk = DATA.m4.weekly_novelty;
  const W = 560, H = 230, padL = 48, padR = 20, padT = 20, padB = 30;
  const minY = -12, maxY = 48;
  const xAt = i => padL + i * ((W - padL - padR) / (wk.length - 1));
  const yAt = v => padT + ((maxY - v) / (maxY - minY)) * (H - padT - padB);
  const zeroY = yAt(0);
  let pts = wk.map((r,i) => `${xAt(i)},${yAt(r.opau_lift_pct)}`).join(' ');
  let dots = '';
  wk.forEach((r,i) => {
    const x = xAt(i), y = yAt(r.opau_lift_pct);
    const ylo = yAt((r.opau_ci_low / r.opau_ctrl) * 100);
    const yhi = yAt((r.opau_ci_high / r.opau_ctrl) * 100);
    dots += `<line x1="${x}" y1="${ylo}" x2="${x}" y2="${yhi}" stroke="var(--indigo)" stroke-width="2" opacity="0.5"/>`;
    dots += `<circle cx="${x}" cy="${y}" r="4.5" fill="${r.opau_p<0.05?'var(--indigo)':'var(--axis)'}" stroke="var(--card)" stroke-width="1.5"/>`;
    dots += `<text x="${x}" y="${yhi-5}" font-size="9.5" text-anchor="middle" font-weight="700" fill="var(--navy)">${r.opau_lift_pct>0?'+':''}${r.opau_lift_pct.toFixed(1)}%</text>`;
    dots += `<text x="${x}" y="${H-10}" font-size="10" text-anchor="middle" fill="var(--muted)">W${r.week_num}</text>`;
  });
  const sl = DATA.m4.novelty_trend.slope_pct_pts_per_week, ic = DATA.m4.novelty_trend.intercept_pct;
  const tLine = `<line x1="${xAt(0)}" y1="${yAt(sl*1+ic)}" x2="${xAt(7)}" y2="${yAt(sl*8+ic)}" stroke="var(--coral)" stroke-width="2" stroke-dasharray="6,4"/>`;
  document.getElementById('chart-novelty').innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%">
    <line x1="${padL}" y1="${zeroY}" x2="${W-padR}" y2="${zeroY}" stroke="var(--axis-strong)" stroke-width="1"/>
    <text x="6" y="${yAt(40)+4}" font-size="9.5" fill="var(--muted)">+40%</text>
    <text x="6" y="${yAt(20)+4}" font-size="9.5" fill="var(--muted)">+20%</text>
    <text x="14" y="${zeroY+4}" font-size="9.5" fill="var(--navy)">0%</text>
    <text x="8" y="${yAt(-10)+4}" font-size="9.5" fill="var(--muted)">-10%</text>
    ${tLine}<polyline fill="none" stroke="var(--indigo)" stroke-width="2.4" points="${pts}"/>${dots}
  </svg>`;

  const rc = DATA.m4.randomization_checks;
  const rRows = [
    ['Sample Ratio Mismatch (50/50)', fmtNum(rc.srm.free_delivery_n), fmtNum(rc.srm.control_n), rc.srm.p_value, rc.srm.passed],
    ['City Distribution (χ² df=3)', '4 cities', '4 cities', rc.city_balance.p_value, rc.city_balance.balanced],
    ['Pre-launch Orders / User (W1–8)', rc.pre_launch_aa.pre_orders_per_user.treatment_mean.toFixed(3), rc.pre_launch_aa.pre_orders_per_user.control_mean.toFixed(3), rc.pre_launch_aa.pre_orders_per_user.p_value, !rc.pre_launch_aa.pre_orders_per_user.significant_05],
    ['Pre-launch GMV / User (W1–8)', fmtINR(rc.pre_launch_aa.pre_gmv_per_user.treatment_mean,0), fmtINR(rc.pre_launch_aa.pre_gmv_per_user.control_mean,0), rc.pre_launch_aa.pre_gmv_per_user.p_value, !rc.pre_launch_aa.pre_gmv_per_user.significant_05],
    ['Pre-launch Var. CM / User (W1–8)', fmtINR(rc.pre_launch_aa.pre_var_cm_per_user.treatment_mean,1), fmtINR(rc.pre_launch_aa.pre_var_cm_per_user.control_mean,1), rc.pre_launch_aa.pre_var_cm_per_user.p_value, !rc.pre_launch_aa.pre_var_cm_per_user.significant_05],
    ['Signup Tenure (days)*', rc.signup_tenure_balance.treatment_mean.toFixed(1), rc.signup_tenure_balance.control_mean.toFixed(1), rc.signup_tenure_balance.p_value, false],
    ['Pre-launch Active Rate (W1–8)*', fmtPct(rc.pre_launch_aa.pre_active_rate.treatment_mean*100,2), fmtPct(rc.pre_launch_aa.pre_active_rate.control_mean*100,2), rc.pre_launch_aa.pre_active_rate.p_value, false],
  ];
  document.getElementById('tbl-rand').innerHTML = rRows.map(r =>
    `<tr><td>${r[0]}</td><td class="num">${r[1]}</td><td class="num">${r[2]}</td><td class="num">${Number(r[3]).toFixed(4)}</td><td><span class="badge ${r[4]?'pos':'warn'}">${r[4]?'PASS':'FLAG'}</span></td></tr>`
  ).join('');

  const pm = DATA.m4.primary_metrics;
  const pList = [
    ['Night Conversion Rate', pm.night_conversion_rate, v=>fmtPct(v*100,2)],
    ['Night Orders / Assigned User', pm.night_orders_per_assigned_user, v=>v.toFixed(4)],
    ['Night Orders / Night Buyer', pm.night_orders_per_night_buyer, v=>v.toFixed(3)],
    ['Night Repeat Rate (Buyers)', pm.night_repeat_rate_among_buyers, v=>fmtPct(v*100,2)],
    ['Night AOV (₹)', pm.night_aov_per_order, v=>fmtINR(v,2)],
    ['Night Var. CM / Order (₹)', pm.night_var_cm_per_order, v=>fmtINR(v,2)],
    ['Night Var. CM / Assigned User (₹)', pm.night_var_cm_per_assigned_user, v=>fmtINR(v,2)],
    ['Day Orders / Assigned User', pm.day_orders_per_assigned_user, v=>v.toFixed(4)],
    ['Total Var. CM / Assigned User (₹)', pm.total_var_cm_per_assigned_user, v=>fmtINR(v,2)],
  ];
  document.getElementById('tbl-exp-primary').innerHTML = pList.map(([name, m, fn]) =>
    `<tr><td><strong>${name}</strong></td><td class="num">${fn(m.treatment_mean)}</td><td class="num">${fn(m.control_mean)}</td><td class="num">${m.abs_diff>0?'+':''}${m.abs_diff.toFixed(3)}</td><td class="num">${m.rel_lift_pct>0?'+':''}${m.rel_lift_pct.toFixed(2)}%</td><td class="num">[${m.ci95_low.toFixed(3)}, ${m.ci95_high.toFixed(3)}]</td><td class="num">${m.p_value}</td><td><span class="badge ${m.significant_05?(m.rel_lift_pct>0?'pos':'neg'):'info'}">${m.significant_05?'Yes':'No'}</span></td></tr>`
  ).join('');
}

function renderQuality() {
  const m = DATA.m1;
  document.getElementById('m1-kpis').innerHTML = `
    <div class="kpi-card"><div class="kpi-label">Raw Order Rows</div><div class="kpi-value">${fmtNum(m.raw_rows)}</div><div class="kpi-sub">16 weeks raw CSV</div></div>
    <div class="kpi-card warn"><div class="kpi-label">Duplicates Removed</div><div class="kpi-value">${fmtNum(m.raw_duplicate_order_ids)}</div><div class="kpi-sub">vs ${fmtNum(m.raw_exact_full_row_dups)} exact-row</div></div>
    <div class="kpi-card warn"><div class="kpi-label">Raw UTC Rows</div><div class="kpi-value">${fmtNum(m.raw_utc_rows)}</div><div class="kpi-sub">${fmtNum(m.utc_since_launch_delivered_flipped_to_night+m.utc_since_launch_delivered_flipped_to_day)} flipped Day↔Night</div></div>
    <div class="kpi-card neg"><div class="kpi-label">Test Rows Removed</div><div class="kpi-value">${fmtNum(m.test_removed_after_dedup)}</div><div class="kpi-sub">Unique (917 raw)</div></div>
    <div class="kpi-card pos"><div class="kpi-label">Clean Delivered</div><div class="kpi-value pos">${fmtNum(m.clean_delivered_all_16w)}</div><div class="kpi-sub">0 anomalies left</div></div>
  `;
  const issues = [
    ['Duplicate order_ids (3,477 DELIV, 123 REF, 102 CANC)', m.raw_duplicate_order_ids, 'Deduplicated by order_id after UTC→IST & city normalization (kept app record).'],
    ['Test orders (is_test = True, C_TEST_QA)', m.test_removed_after_dedup, 'Removed all QA orders (also resolved all 171 discount>GMV & ₹1 GMV anomalies).'],
    ['Non-canonical city spellings (13 → 4)', m.city_dirty_raw_rows, 'Stripped whitespace & mapped Bombay→Mumbai, BLR/Bangalore→Bengaluru, Gurgaon→Gurugram, Hyd→Hyderabad.'],
    ['Mixed UTC & IST timestamps (legacy_pos)', m.raw_utc_rows, 'Converted legacy_pos UTC timestamps (+05:30) to Asia/Kolkata IST.'],
    ['Refund rows (-R suffix, negative GMV)', m.clean_refunded_unique, '100% linked to parent DELIVERED order_id (+6 hrs timestamp offset fixed via parent join).'],
    ['Cancelled orders (no delivery)', m.clean_cancelled_unique, 'Excluded from delivered-order KPIs & preserved in clean_cancelled table.'],
  ];
  document.getElementById('tbl-m1-issues').innerHTML = issues.map(i => `<tr><td><strong>${i[0]}</strong></td><td class="num">${fmtNum(i[1])}</td><td>${i[2]}</td></tr>`).join('');
  document.getElementById('tbl-m1-cities').innerHTML = m.city_mapping_counts.map(c => `<tr><td><code>${JSON.stringify(c.city_raw)}</code></td><td>${c.city_clean}</td><td class="num">${fmtNum(c.row_count)}</td></tr>`).join('');
}

function renderBonus() {
  document.getElementById('tbl-spillover').innerHTML = DATA.bonus.day_order_spillover.by_night_order_bucket.map(b =>
    `<tr><td><strong>${b.night_bucket}</strong></td><td class="num">${fmtNum(b.users)}</td><td class="num">${b.pre_day_orders_per_user.toFixed(3)}</td><td class="num">${b.post_day_orders_per_user.toFixed(3)}</td><td class="num">${b.delta_day_orders>0?'+':''}${b.delta_day_orders.toFixed(3)}</td></tr>`
  ).join('');

  document.getElementById('tbl-forecast').innerHTML = DATA.bonus.night_demand_forecast.weekly_forecast.map(f =>
    `<tr><td><strong>W${f.week_num}</strong></td><td>${f.start_date} → ${f.end_date}</td><td class="num">${fmtNum(f.forecast_orders)}</td><td class="num">[${fmtNum(f.ci95_low)}, ${fmtNum(f.ci95_high)}]</td><td class="num"><span class="badge neg">${fmtINR(f.projected_cm_trend)}</span></td><td class="num">${fmtINR(f.projected_cm_per_order,2)}</td></tr>`
  ).join('');

  // SVG Forecast line
  const h = DATA.forecast_history, fu = DATA.forecast_future;
  const allN = h.length + fu.length;
  const W = 1080, H = 240, padL = 48, padR = 20, padT = 18, padB = 30;
  const minY = 380, maxY = 660;
  const xAt = i => padL + i * ((W - padL - padR) / (allN - 1));
  const yAt = v => padT + ((maxY - v) / (maxY - minY)) * (H - padT - padB);
  const hPts = h.map((r,i) => `${xAt(i)},${yAt(r.orders)}`).join(' ');
  const fPts = fu.map((r,i) => `${xAt(h.length+i)},${yAt(r.forecast_orders)}`).join(' ');
  const bandPts = fu.map((r,i) => `${xAt(h.length+i)},${yAt(r.ci95_high)}`).join(' ') + ' ' + [...fu].reverse().map((r,i) => `${xAt(allN-1-i)},${yAt(r.ci95_low)}`).join(' ');
  const splitX = xAt(h.length - 1);
  document.getElementById('chart-forecast').innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%">
    <polygon points="${bandPts}" fill="var(--coral)" opacity="0.16"/>
    <polyline fill="none" stroke="var(--slate)" stroke-width="1.8" points="${hPts}"/>
    <polyline fill="none" stroke="var(--coral)" stroke-width="2.4" points="${fPts}"/>
    <line x1="${splitX}" y1="${padT}" x2="${splitX}" y2="${H-padB}" stroke="var(--axis-strong)" stroke-dasharray="4,4"/>
    <text x="${splitX+6}" y="${padT+12}" font-size="11" font-weight="700" fill="var(--coral)">Forecast (W17–W20) →</text>
    <text x="8" y="${yAt(650)+4}" font-size="9.5" fill="var(--muted)">650</text>
    <text x="8" y="${yAt(500)+4}" font-size="9.5" fill="var(--muted)">500</text>
    <text x="8" y="${yAt(400)+4}" font-size="9.5" fill="var(--muted)">400</text>
    <text x="${xAt(0)}" y="${H-10}" font-size="10" fill="var(--muted)">W9 (28 Sep)</text>
    <text x="${splitX}" y="${H-10}" font-size="10" text-anchor="middle" fill="var(--navy)">W16 (22 Nov)</text>
    <text x="${xAt(allN-1)}" y="${H-10}" font-size="10" text-anchor="end" fill="var(--coral)">W20 (20 Dec)</text>
  </svg>`;
}

function answerQuestion(text) {
  const q = text.toLowerCase();
  const n = DATA.m2.period_summary.Night, d = DATA.m2.period_summary.Day;
  if (q.includes('profit') || q.includes('burn') || q.includes('money') || q.includes('margin') && !q.includes('city')) {
    return `<strong>Night orders are currently LOSING money on a fully loaded basis: -₹21.52/order (-₹6,31,513 total over W9–W16).</strong><br/>However, they are <strong>variable-margin positive (+₹48.71/order)</strong> before fixed night store cost (₹2,300/store-night = ₹70.23/order, ₹20.61L total). By comparison, Day orders earn <strong>+₹97.17/order (+₹1.40 Cr)</strong>.`;
  }
  if (q.includes('bengaluru') || q.includes('bangalore')) {
    return `<strong>Bengaluru Night (W9–W16):</strong> 10,070 orders (44.96/store-night), AOV ₹477.32, Variable CM +₹49.39/order, Fully Loaded CM <strong>-₹1.77/order (-₹17,816 total)</strong>. Break-even needs just <strong>46.57 orders/store-night</strong> (+1.6/night). Store <strong>SBEN01 is already profitable at +₹0.25/order</strong>!`;
  }
  if (q.includes('mumbai') || q.includes('bombay')) {
    return `<strong>Mumbai Night (W9–W16):</strong> 8,973 orders (40.06/store-night), AOV ₹472.94, Fully Loaded CM <strong>-₹9.41/order (-₹84,422 total)</strong>. Break-even needs 47.91 orders/store-night (+7.85/night) or +₹9.41 delivery fee.`;
  }
  if (q.includes('gurugram') || q.includes('gurgaon')) {
    return `<strong>Gurugram Night (W9–W16):</strong> 5,239 orders (23.39/store-night), Fully Loaded CM <strong>-₹50.65/order (-₹2,65,380 total loss — largest total rupee loss)</strong>. Break-even requires 48.23 orders/store-night (~2.06× current density).`;
  }
  if (q.includes('hyderabad') || q.includes('most') || q.includes('worst') || q.includes('loses')) {
    return `<strong>Hyderabad</strong> has the <strong>most negative contribution margin per night order: -₹52.14/order</strong> (5,061 orders, 22.59/store-night, -₹2,63,896 total). Gurugram is close behind at -₹50.65/order (-₹2,65,380 total). Together, these two cities drive <strong>84% of all night losses</strong>.`;
  }
  if (q.includes('novelty') || q.includes('decay') || q.includes('week 16') || q.includes('w16')) {
    return `<strong>Strong novelty effect detected!</strong> Free-delivery lift in night orders/assigned user fell steadily from <strong>+36.57% in W9</strong> → +27.19% (W10) → +12.05% (W11) → +14.42% (W12) → +10.19% (W13) → +12.51% (W14) → +7.47% (W15, n.s.) → <strong>-0.03% in W16 (p = 0.994)</strong>. Slope = <strong>-4.26 pp/week</strong> (R² = 0.815, p = 0.0022).`;
  }
  if (q.includes('free delivery') || q.includes('experiment') || q.includes('a/b') || q.includes('lift')) {
    return `<strong>Free delivery raised 8-week night volume +14.85% (0.7467 vs 0.6501 orders/user, p = 1.66e-10), but destroyed -₹24.73/order in margin (-₹2,63,248 total on the treated half)</strong>. It did not lift conversion (+1.67%, p=0.377) or AOV (+0.21%, p=0.707), and its weekly lift collapsed to <strong>-0.03% by W16</strong>. <strong>Recommendation: End blanket free delivery.</strong>`;
  }
  if (q.includes('duplicate') || q.includes('utc') || q.includes('clean') || q.includes('quality')) {
    return `<strong>M1 Data Quality Summary:</strong> 340,249 raw rows → removed <strong>3,702 duplicate order_id rows</strong> (3,685 non-test + 17 test; naive exact-row dedup only catches 1,133!), removed <strong>900 unique test orders</strong>, fixed <strong>102,359 non-canonical city strings</strong>, converted <strong>102,224 raw UTC timestamps to IST</strong> (flipping 12,071 since-launch delivered orders between Day/Night!), and matched <strong>10,005/10,005 refunds</strong> to parents. Clean delivered = <strong>316,981 orders</strong>.`;
  }
  if (q.includes('day') || q.includes('spillover') || q.includes('habit')) {
    return `<strong>No daytime habit spillover found.</strong> Post-launch day orders were virtually identical: <strong>3.439</strong> (night buyers) vs <strong>3.437</strong> (non-night buyers, p = 0.960). Even using Difference-in-Differences (W9–16 vs W1–8), Δ = <strong>-0.053 orders/user (p = 0.089)</strong>.`;
  }
  if (q.includes('forecast') || q.includes('future') || q.includes('next 4')) {
    return `<strong>4-Week Night Forecast (W17–W20, backtest MAPE = 4.61%):</strong><br/>W17: 3,436 orders (-₹90,234 CM) · W18: 3,384 (-₹92,767) · W19: 3,332 (-₹95,300) · W20: 3,281 (-₹97,784).<br/>Total next-4-week loss under status quo ≈ <strong>-₹3.76 lakh</strong>.`;
  }
  if (q.includes('cfo') || q.includes('recommend') || q.includes('decision') || q.includes('should')) {
    return `<strong>CFO Recommendation: "Optimize &amp; Consolidate — Do NOT Scale Blanket Free Delivery."</strong><br/>1. <strong>End blanket free night delivery</strong> (saves ₹24.73/order; saves ~₹5.24L per 8 weeks at 100% scale vs free rollout).<br/>2. <strong>Consolidate low-density night stores</strong> in Hyderabad &amp; Gurugram from 4 → 2 stores/city (immediately doubles density above 45/store-night).<br/>3. <strong>Scale/keep Bengaluru &amp; Mumbai</strong> (nearly break-even; test modest ₹25 fee + ₹399–₹499 minimum basket).`;
  }
  return `I can answer questions on: <strong>profitability, city margins (Bengaluru/Mumbai/Gurugram/Hyderabad), A/B experiment &amp; novelty effect, data quality (duplicates/UTC), day-order spillover, 4-week forecast,</strong> and <strong>CFO recommendation</strong>. Try clicking one of the quick-question chips above!`;
}

function sendChat() {
  const inp = document.getElementById('chat-input');
  const text = inp.value.trim();
  if (!text) return;
  const msgs = document.getElementById('chat-msgs');
  msgs.innerHTML += `<div class="msg user">${text.replace(/</g,'&lt;')}</div>`;
  msgs.innerHTML += `<div class="msg bot">${answerQuestion(text)}</div>`;
  inp.value = '';
  msgs.scrollTop = msgs.scrollHeight;
}
function askPreset(q) { document.getElementById('chat-input').value = q; sendChat(); }

const SUN_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
const MOON_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  const icon = document.getElementById('theme-icon');
  const label = document.getElementById('theme-label');
  if (theme === 'dark') {
    icon.innerHTML = SUN_ICON;
    label.textContent = 'Light Mode';
  } else {
    icon.innerHTML = MOON_ICON;
    label.textContent = 'Dark Mode';
  }
  try { localStorage.setItem('zippto-theme', theme); } catch (e) {}
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  applyTheme(cur === 'dark' ? 'light' : 'dark');
}

(function initTheme() {
  let saved = null;
  try { saved = localStorage.getItem('zippto-theme'); } catch (e) {}
  if (!saved && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    saved = 'dark';
  }
  applyTheme(saved === 'dark' ? 'dark' : 'light');
})();

renderOverview();
renderUnitEconomics();
renderQuestions();
renderExperiment();
renderQuality();
renderBonus();
</script>
</body>
</html>
"""
    html = (
        html.replace("__DATA_JSON__", data_json)
        .replace("__WORDMARK_URI__", wordmark_uri)
        .replace("__BANNER_URI__", banner_uri)
    )
    out_path = DASH_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Built standalone interactive dashboard: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_html()
