"""
Step 5: Generate High-Resolution Executive Charts + Dashboard Aggregated JSON
Creates 9 publication-ready PNG charts in outputs/charts/ and compact cube data
in outputs/dashboard_data.json for instant zero-latency interactive filtering.
"""

from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "outputs"
DATA_DIR = PROJECT_DIR / "data"
CHART_DIR = OUT_DIR / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

# Consistent executive color palette
NAVY = "#0F172A"
SLATE = "#475569"
INDIGO = "#4F46E5"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#E11D48"
GREEN = "#16A34A"
LIGHT_BG = "#F8FAFC"
GRID = "#E2E8F0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 180,
    "savefig.bbox": "tight",
})


def make_charts():
    with open(OUT_DIR / "m1_audit.json", "r", encoding="utf-8") as f:
        m1 = json.load(f)
    with open(OUT_DIR / "m2_unit_economics.json", "r", encoding="utf-8") as f:
        m2 = json.load(f)
    with open(OUT_DIR / "m4_experiment.json", "r", encoding="utf-8") as f:
        m4 = json.load(f)
    with open(OUT_DIR / "bonus_analyses.json", "r", encoding="utf-8") as f:
        bonus = json.load(f)

    # ------------------------------------------------------------------
    # Chart 1: M1 Data Cleaning Funnel & Issues Summary
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [1.1, 1.0]})
    stages = ["Raw Rows\n(orders.csv)", "After Dedup\n(order_id)", "After Removing\nTest Orders", "Delivered Only\n(Clean Set)"]
    counts = [
        m1["raw_rows"],
        m1["raw_rows"] - m1["raw_duplicate_order_ids"],
        m1["raw_rows"] - m1["raw_duplicate_order_ids"] - m1["test_removed_after_dedup"],
        m1["clean_delivered_all_16w"],
    ]
    colors = [SLATE, INDIGO, AMBER, TEAL]
    bars = ax1.bar(stages, counts, color=colors, width=0.62)
    for b, c in zip(bars, counts):
        ax1.text(b.get_x() + b.get_width()/2, c + 4500, f"{c:,}", ha="center", va="bottom", fontweight="bold", fontsize=9.5, color=NAVY)
    ax1.set_ylim(0, 390000)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x/1000)}K"))
    ax1.set_title("M1: Cleaning Pipeline Row Counts", fontweight="bold", fontsize=11.5, color=NAVY, pad=10)
    ax1.tick_params(axis="x", labelsize=8.5)

    issues = [
        "Non-canonical city names\n(fixed in place)",
        "UTC timestamps\n(converted to IST)",
        "Refund rows (-R)\n(linked to parent)",
        "Duplicate order_ids\n(removed)",
        "Unique test orders\n(removed)",
    ]
    issue_vals = [
        m1["city_dirty_raw_rows"],
        m1["raw_utc_rows"],
        m1["clean_refunded_unique"],
        m1["raw_duplicate_order_ids"],
        m1["test_removed_after_dedup"],
    ]
    y_pos = np.arange(len(issues))[::-1]
    icolors = [INDIGO, AMBER, CORAL, "#9333EA", "#64748B"]
    ibars = ax2.barh(y_pos, issue_vals, color=icolors, height=0.58)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(issues, fontsize=8.8)
    for b, v in zip(ibars, issue_vals):
        ax2.text(v + 1800, b.get_y() + b.get_height()/2, f"{v:,}", va="center", fontweight="bold", fontsize=9, color=NAVY)
    ax2.set_xlim(0, 125000)
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x/1000)}K"))
    ax2.set_title("M1: Data Quality Issues Found & Resolved", fontweight="bold", fontsize=11.5, color=NAVY, pad=10)
    fig.suptitle("Zippto Night Owl — Data Quality Audit (M1)", fontsize=13.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHART_DIR / "01_m1_data_quality_funnel.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 2: M2 Contribution Margin Waterfall (Night vs Day per Order)
    # ------------------------------------------------------------------
    night = m2["period_summary"]["Night"]
    day = m2["period_summary"]["Day"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.0), sharey=True)
    for ax, d, title in [(ax1, night, "Night Orders (00:00-04:00 IST) | n=29,343"), (ax2, day, "Day Orders (04:00-24:00 IST) | n=144,383")]:
        steps = ["Goods GM\n(22%)", "+ Delivery\nFee", "Net\nRevenue", "- Rider\nCost", "- Packaging\nCost", "- Store\nCost", "Contrib.\nMargin"]
        gm = d["goods_gross_margin"] / d["orders"]
        fee = d["avg_delivery_fee"]
        nr = d["net_revenue_per_order"]
        rc = -d["rider_cost_per_order"]
        pc = -d["packaging_cost_per_order"]
        sc = -d["night_store_cost_per_order"]
        cm = d["cm_per_order"]

        bottoms = [0, gm, 0, nr + rc, nr + rc + pc, nr + rc + pc + sc, 0]
        heights = [gm, fee, nr, -rc, -pc, -sc, cm]
        bcolors = [TEAL, TEAL, INDIGO, CORAL, CORAL, CORAL, GREEN if cm >= 0 else CORAL]

        for i in range(len(steps)):
            if i == 6 and cm < 0:
                ax.bar(i, abs(cm), bottom=cm, color=bcolors[i], width=0.62, edgecolor="white")
                ax.text(i, cm - 4, f"-₹{abs(cm):.2f}", ha="center", va="top", fontweight="bold", fontsize=9, color=CORAL)
            else:
                ax.bar(i, heights[i], bottom=bottoms[i], color=bcolors[i], width=0.62, edgecolor="white")
                val_txt = f"₹{nr:.1f}" if i == 2 else (f"₹{cm:.2f}" if i == 6 else (f"+₹{heights[i]:.1f}" if i in (0, 1) else ("₹0" if heights[i] == 0 else f"-₹{heights[i]:.1f}")))
                y_txt = bottoms[i] + heights[i] + 3
                ax.text(i, y_txt, val_txt, ha="center", va="bottom", fontweight="bold", fontsize=8.3, color=NAVY)
        ax.axhline(0, color=NAVY, linewidth=1.0)
        ax.set_xticks(range(len(steps)))
        ax.set_xticklabels(steps, fontsize=8)
        ax.set_title(title, fontweight="bold", fontsize=11, color=NAVY, pad=10)
    ax1.set_ylabel("INR per Order (₹)", fontweight="bold", fontsize=10, color=NAVY)
    ax1.set_ylim(-42, 162)
    fig.suptitle("M2: Unit Economics Waterfall per Order (Since Launch, W9–W16)", fontsize=13.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHART_DIR / "02_m2_unit_economics_waterfall.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 3: M2 City Night CM/Order & Orders per Store-Night
    # ------------------------------------------------------------------
    cp = pd.DataFrame(m2["city_period"])
    cp_n = cp[cp["period"] == "Night"].sort_values("cm_per_order")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6))
    y = np.arange(len(cp_n))
    bars = ax1.barh(y, cp_n["cm_per_order"], color=[CORAL if v < -20 else AMBER for v in cp_n["cm_per_order"]], height=0.55)
    ax1.axvline(0, color=NAVY, linewidth=1.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(cp_n["city"], fontsize=10, fontweight="bold")
    for b, v in zip(bars, cp_n["cm_per_order"]):
        ax1.text(v - 1.5, b.get_y() + b.get_height()/2, f"-₹{abs(v):.2f}", va="center", ha="right", color="white", fontweight="bold", fontsize=9)
    ax1.set_xlim(-66, 8)
    ax1.set_xlabel("Contribution Margin per Night Order (₹)", fontweight="bold")
    ax1.set_title("Fully Loaded CM per Night Order by City", fontweight="bold", fontsize=11, color=NAVY)

    be = pd.DataFrame(m2["breakeven_by_city"]).set_index("city").loc[cp_n["city"]].reset_index()
    w = 0.35
    ax2.barh(y - w/2, be["actual_orders_per_store_night"], height=w, color=INDIGO, label="Actual")
    ax2.barh(y + w/2, be["breakeven_orders_per_store_night"], height=w, color="#CBD5E1", edgecolor=SLATE, label="Break-even Required")
    for i, (act, req) in enumerate(zip(be["actual_orders_per_store_night"], be["breakeven_orders_per_store_night"])):
        ax2.text(act + 0.8, i - w/2, f"{act:.1f}", va="center", fontsize=8.5, fontweight="bold", color=INDIGO)
        ax2.text(req + 0.8, i + w/2, f"{req:.1f}", va="center", fontsize=8.5, color=SLATE)
    ax2.set_yticks(y)
    ax2.set_yticklabels(be["city"], fontsize=10, fontweight="bold")
    ax2.set_xlim(0, 62)
    ax2.set_xlabel("Orders per Store-Night", fontweight="bold")
    ax2.set_title("Actual vs Break-even Night Store Density", fontweight="bold", fontsize=11, color=NAVY)
    ax2.legend(loc="lower right", frameon=True)
    fig.suptitle("M2: Why Hyderabad & Gurugram Drive 84% of Night Losses", fontsize=13.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHART_DIR / "03_m2_city_night_profitability.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 4: M2 Hourly Order Volume & Contribution Margin per Order
    # ------------------------------------------------------------------
    hr = pd.DataFrame(m2["by_hour"])
    fig, ax1 = plt.subplots(figsize=(12, 4.8))
    bar_colors = [CORAL if h in (0, 1, 2, 3) else TEAL for h in hr["hour_ist"]]
    ax1.bar(hr["hour_ist"], hr["orders"], color=bar_colors, alpha=0.82, label="Order Volume")
    ax1.set_xlabel("Hour of Day (IST)", fontweight="bold")
    ax1.set_ylabel("Delivered Orders (W9–W16)", fontweight="bold", color=NAVY)
    ax1.set_xticks(range(24))
    ax1.set_ylim(0, 16500)
    ax2 = ax1.twinx()
    valid_hr = hr[hr["orders"] > 0]
    ax2.plot(valid_hr["hour_ist"], valid_hr["cm_per_order"], color=NAVY, marker="o", linewidth=2.2, markersize=5, label="CM / Order (₹)")
    ax2.axhline(0, color=CORAL, linestyle=":", linewidth=1.2)
    ax2.set_ylabel("Contribution Margin per Order (₹)", fontweight="bold", color=NAVY)
    ax2.set_ylim(-40, 125)
    ax1.set_title("M2: Hourly Order Volume & Contribution Margin per Order (Since Launch, IST)", fontsize=13, fontweight="bold", color=NAVY, pad=12)
    # Manual legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, ["Night/Day Orders (Red=Night, Teal=Day)", "CM / Order (₹)"], loc="upper left", frameon=True)
    plt.savefig(CHART_DIR / "04_m2_hourly_margin_profile.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 5: M2 Store-Level Night CM (Showing SBEN01 Profitable!)
    # ------------------------------------------------------------------
    st = pd.DataFrame(m2["by_store"]).sort_values("cm_per_order", ascending=True)
    fig, ax = plt.subplots(figsize=(11, 6.2))
    scols = [GREEN if v > 0 else (AMBER if v > -20 else CORAL) for v in st["cm_per_order"]]
    bars = ax.barh(st["store_id"] + " (" + st["city"] + ")", st["cm_per_order"], color=scols, height=0.65)
    ax.axvline(0, color=NAVY, linewidth=1.0)
    for b, v in zip(bars, st["cm_per_order"]):
        offset = 0.8 if v >= 0 else -0.8
        ha = "left" if v >= 0 else "right"
        ax.text(v + offset, b.get_y() + b.get_height()/2, f"₹{v:+.2f}", va="center", ha=ha, fontsize=8, fontweight="bold", color=NAVY)
    ax.set_xlim(-64, 12)
    ax.set_xlabel("Fully Loaded Contribution Margin per Night Order (₹)", fontweight="bold")
    ax.set_title("M2: All 16 Night-Enabled Stores — Only SBEN01 (Bengaluru) Is Profitable (+₹0.25/order)", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    plt.savefig(CHART_DIR / "05_m2_store_night_cm.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 6: M4 A/B Experiment Summary (Lift with 95% CIs)
    # ------------------------------------------------------------------
    pm = m4["primary_metrics"]
    metrics_info = [
        ("Night Orders / Assigned User", pm["night_orders_per_assigned_user"]),
        ("Night Repeat Rate (Buyers)", pm["night_repeat_rate_among_buyers"]),
        ("Night Conversion Rate", pm["night_conversion_rate"]),
        ("Night AOV (GMV / Order)", pm["night_aov_per_order"]),
        ("Day Orders / Assigned User", pm["day_orders_per_assigned_user"]),
        ("Night Var. CM / Assigned User", pm["night_var_cm_per_assigned_user"]),
        ("Night Var. CM / Order", pm["night_var_cm_per_order"]),
    ]
    labels = [x[0] for x in metrics_info][::-1]
    lifts = [x[1]["rel_lift_pct"] for x in metrics_info][::-1]
    ci_lows = [(x[1]["ci95_low"] / abs(x[1]["control_mean"])) * 100.0 for x in metrics_info][::-1]
    ci_highs = [(x[1]["ci95_high"] / abs(x[1]["control_mean"])) * 100.0 for x in metrics_info][::-1]
    sigs = [x[1]["significant_05"] for x in metrics_info][::-1]

    fig, ax = plt.subplots(figsize=(11.5, 5.2))
    y = np.arange(len(labels))
    for i in range(len(labels)):
        col = (GREEN if lifts[i] > 0 else CORAL) if sigs[i] else "#94A3B8"
        ax.errorbar(
            lifts[i], y[i],
            xerr=[[lifts[i] - ci_lows[i]], [ci_highs[i] - lifts[i]]],
            fmt="o", color=col, ecolor=col, elinewidth=2.4, capsize=5, markersize=8
        )
        txt = f"{lifts[i]:+.1f}%" + (" *" if sigs[i] else " (n.s.)")
        ax.text(ci_highs[i] + 1.8, y[i], txt, va="center", fontsize=8.8, fontweight="bold", color=NAVY)
    ax.axvline(0, color=NAVY, linestyle="--", linewidth=1.0)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.5, fontweight="bold")
    ax.set_xlim(-50, 34)
    ax.set_xlabel("Relative Lift: Free Delivery vs Control (%, with 95% CI)", fontweight="bold")
    ax.set_title("M4: Free Delivery Experiment — Volume Rises +14.9%, Margin Collapses -31.0% / User", fontsize=12.5, fontweight="bold", color=NAVY, pad=10)
    plt.savefig(CHART_DIR / "06_m4_experiment_lift_ci.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 7: M4 NOVELTY EFFECT — Weekly Lift Decay (W9-W16)
    # ------------------------------------------------------------------
    wk = pd.DataFrame(m4["weekly_novelty"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    x = wk["week_num"]
    y_lift = wk["opau_lift_pct"]
    err_lo = (wk["opau_diff"] - wk["opau_ci_low"]) / wk["opau_ctrl"] * 100.0
    err_hi = (wk["opau_ci_high"] - wk["opau_diff"]) / wk["opau_ctrl"] * 100.0

    ax1.errorbar(x, y_lift, yerr=[err_lo, err_hi], fmt="o-", color=INDIGO, linewidth=2.2, markersize=7, capsize=4, label="Weekly % Lift (95% CI)")
    # Trend line
    slope = m4["novelty_trend"]["slope_pct_pts_per_week"]
    intercept = m4["novelty_trend"]["intercept_pct"]
    trend_y = slope * (x - 8) + intercept
    ax1.plot(x, trend_y, color=CORAL, linestyle="--", linewidth=1.8, label=f"Trend: {slope:.2f} pp/wk (R²={m4['novelty_trend']['r_squared']:.2f})")
    ax1.axhline(0, color=NAVY, linewidth=1.0)
    for xi, yi, ehi in zip(x, y_lift, err_hi):
        lbl = f"{yi:.1f}%" if abs(yi) < 0.05 else f"{yi:+.1f}%"
        ax1.text(xi, yi + ehi + 1.4, lbl, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"W{w}" for w in x])
    ax1.set_ylabel("% Lift in Night Orders / Assigned User", fontweight="bold")
    ax1.set_title("Free-Delivery Lift Collapses to Zero by Week 16", fontweight="bold", fontsize=11, color=NAVY)
    ax1.set_ylim(-14, 52)
    ax1.legend(loc="upper right", frameon=True)

    ax2.plot(x, wk["opau_fd"], "o-", color=TEAL, linewidth=2.2, markersize=6, label="Free Delivery (₹0)")
    ax2.plot(x, wk["opau_ctrl"], "s-", color=SLATE, linewidth=2.2, markersize=6, label="Control (₹25)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"W{w}" for w in x])
    ax2.set_ylabel("Night Orders per Assigned User", fontweight="bold")
    ax2.set_title("Weekly Night Orders / User: Groups Converge", fontweight="bold", fontsize=11, color=NAVY)
    ax2.set_ylim(0.068, 0.118)
    ax2.legend(loc="upper right", frameon=True)
    fig.suptitle("M4: Strong Novelty Effect — Free Delivery Fails to Build Lasting Demand", fontsize=13.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHART_DIR / "07_m4_novelty_effect.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 8: Bonus 1 — Day-Order Spillover Check (Selection vs DiD)
    # ------------------------------------------------------------------
    sp = pd.DataFrame(bonus["day_order_spillover"]["by_night_order_bucket"])
    fig, ax = plt.subplots(figsize=(10, 4.6))
    x = np.arange(len(sp))
    w = 0.34
    ax.bar(x - w/2, sp["pre_day_orders_per_user"], width=w, color="#94A3B8", label="Pre-Launch (W1–W8) Day Orders / User")
    ax.bar(x + w/2, sp["post_day_orders_per_user"], width=w, color=INDIGO, label="Post-Launch (W9–W16) Day Orders / User")
    for i, (pr, po) in enumerate(zip(sp["pre_day_orders_per_user"], sp["post_day_orders_per_user"])):
        ax.text(i - w/2, pr + 0.04, f"{pr:.2f}", ha="center", fontsize=8.5, color=SLATE, fontweight="bold")
        ax.text(i + w/2, po + 0.04, f"{po:.2f}", ha="center", fontsize=8.5, color=INDIGO, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(sp["night_bucket"], fontweight="bold")
    ax.set_ylim(0, 4.3)
    ax.set_ylabel("Day Orders per Customer (8-week window)", fontweight="bold")
    ax.set_title("Bonus 1: Do Night Users Order More During the Day? No (DiD = -0.053, p = 0.089)", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    ax.legend(loc="lower right", frameon=True)
    plt.savefig(CHART_DIR / "08_bonus_day_spillover.png")
    plt.close()

    # ------------------------------------------------------------------
    # Chart 9: Bonus 2 — 4-Week Night Demand Forecast (W17-W20)
    # ------------------------------------------------------------------
    hist = pd.read_csv(OUT_DIR / "bonus_daily_night_history.csv")
    fut = pd.read_csv(OUT_DIR / "bonus_daily_night_forecast.csv")
    hist["dt"] = pd.to_datetime(hist["order_date"])
    fut["dt"] = pd.to_datetime(fut["order_date"])

    fig, ax = plt.subplots(figsize=(12.5, 4.8))
    ax.plot(hist["dt"], hist["orders"], color=SLATE, linewidth=1.4, alpha=0.85, label="Actual Daily Night Orders (W9–W16)")
    ax.plot(hist["dt"], hist["fitted"], color=INDIGO, linewidth=1.8, linestyle="--", label="In-sample Trend + DoW Fit")
    ax.plot(fut["dt"], fut["forecast_orders"], color=CORAL, linewidth=2.2, label="4-Week Forecast (W17–W20)")
    ax.fill_between(fut["dt"], fut["ci95_low"], fut["ci95_high"], color=CORAL, alpha=0.14, label="95% Prediction Interval")
    ax.fill_between(fut["dt"], fut["ci80_low"], fut["ci80_high"], color=CORAL, alpha=0.22, label="80% Prediction Interval")
    ax.axvline(pd.Timestamp("2026-11-22 12:00"), color=NAVY, linestyle=":", linewidth=1.2)
    ax.text(pd.Timestamp("2026-11-23"), 625, "Forecast →", fontsize=9, fontweight="bold", color=CORAL)
    ax.set_ylabel("Night Orders per Day", fontweight="bold")
    ax.set_title(f"Bonus 2: 4-Week Night Demand Forecast (Backtest MAPE = {bonus['night_demand_forecast']['backtest_mape_pct']}%)", fontsize=12.5, fontweight="bold", color=NAVY, pad=10)
    ax.legend(loc="lower left", frameon=True, fontsize=8.5)
    fig.autofmt_xdate()
    plt.savefig(CHART_DIR / "09_bonus_demand_forecast.png")
    plt.close()

    print(f"Generated 9 charts in {CHART_DIR}")


def build_dashboard_cube():
    """
    Build a compact pre-aggregated JSON cube so the interactive web dashboard
    supports instant multi-filtering by City, Hour Band, Week, and Experiment Group
    with drill-down by Store and Day — all inside a single standalone HTML file!
    """
    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cs = json.load(f)
    GM_RATE = cs["gross_margin_on_goods"]
    PKG_COST = cs["packaging_cost_per_order"]
    STORE_NIGHT_COST = cs["night_store_cost_per_store_per_night_inr"]

    orders = pd.read_csv(OUT_DIR / "cleaned_delivered_orders.csv")
    stores = pd.read_csv(DATA_DIR / "stores.csv")
    with open(OUT_DIR / "m1_audit.json", "r", encoding="utf-8") as f:
        m1 = json.load(f)
    with open(OUT_DIR / "m2_unit_economics.json", "r", encoding="utf-8") as f:
        m2 = json.load(f)
    with open(OUT_DIR / "m3_answers.json", "r", encoding="utf-8") as f:
        m3 = json.load(f)
    with open(OUT_DIR / "m4_experiment.json", "r", encoding="utf-8") as f:
        m4 = json.load(f)
    with open(OUT_DIR / "bonus_analyses.json", "r", encoding="utf-8") as f:
        bonus = json.load(f)

    orders["net_revenue"] = GM_RATE * (orders["gmv"] - orders["discount"]) + orders["delivery_fee"]
    orders["var_cm"] = orders["net_revenue"] - orders["rider_cost_per_order"] - PKG_COST

    # Main interactive cube: city x hour_band x week_num x experiment_group
    # Include unique customers & repeat customers approximations AND exact store-level drilldown
    cube = orders.groupby(["city", "hour_band", "week_num", "experiment_group", "is_night", "since_launch"]).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        var_cm=("var_cm", "sum"),
        on_time_orders=("on_time", "sum"),
        refund_amount=("refund_amount", "sum"),
        refund_orders=("is_refunded", "sum"),
        unique_customers=("customer_id", "nunique"),
        repeat_customers=("customer_id", lambda s: int((s.value_counts() >= 2).sum())),
    ).reset_index()

    # Compact array-of-tuples format for tiny file size & instant JS filtering
    cube_records = []
    for _, r in cube.iterrows():
        cube_records.append([
            r["city"],
            r["hour_band"],
            int(r["week_num"]),
            r["experiment_group"],
            int(bool(r["is_night"])),
            int(bool(r["since_launch"])),
            int(r["orders"]),
            round(float(r["gmv"]), 2),
            round(float(r["discount"]), 2),
            round(float(r["delivery_fee"]), 2),
            round(float(r["net_revenue"]), 2),
            round(float(r["rider_cost"]), 2),
            round(float(r["var_cm"]), 2),
            int(r["on_time_orders"]),
            round(float(r["refund_amount"]), 2),
            int(r["refund_orders"]),
            int(r["unique_customers"]),
            int(r["repeat_customers"]),
        ])

    # Store-level drill-down (since launch, night vs day)
    sl = orders[orders["since_launch"] == True]
    st_cube = sl.groupby(["store_id", "city", "period", "experiment_group", "night_enabled"]).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        var_cm=("var_cm", "sum"),
        on_time_orders=("on_time", "sum"),
        refund_amount=("refund_amount", "sum"),
    ).reset_index()

    store_records = []
    for _, r in st_cube.iterrows():
        store_records.append([
            r["store_id"], r["city"], r["period"], r["experiment_group"], int(bool(r["night_enabled"])),
            int(r["orders"]), round(float(r["gmv"]), 2), round(float(r["net_revenue"]), 2),
            round(float(r["rider_cost"]), 2), round(float(r["var_cm"]), 2),
            int(r["on_time_orders"]), round(float(r["refund_amount"]), 2),
        ])

    # Also build exact customer repeat lookup summary for unfiltered slices (since launch Night = 85.72%)
    # and city x experiment exact repeat rates
    cust_repeat_summary = {}
    sl_n = sl[sl["is_night"] == True]
    for scope_name, df_s in [("ALL", sl_n), ("control", sl_n[sl_n["experiment_group"] == "control"]), ("free_delivery", sl_n[sl_n["experiment_group"] == "free_delivery"])]:
        vc = df_s.groupby("customer_id").size()
        cust_repeat_summary[scope_name] = {"buyers": int(len(vc)), "repeat": int((vc >= 2).sum())}
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        vc = sl_n[sl_n["city"] == city].groupby("customer_id").size()
        cust_repeat_summary[f"city_{city}"] = {"buyers": int(len(vc)), "repeat": int((vc >= 2).sum())}

    hist = pd.read_csv(OUT_DIR / "bonus_daily_night_history.csv")
    fut = pd.read_csv(OUT_DIR / "bonus_daily_night_forecast.csv")

    bundle = {
        "meta": {
            "generated": "2026-12-24",
            "gross_margin_rate": GM_RATE,
            "packaging_cost_per_order": PKG_COST,
            "night_store_cost_per_store_per_night": STORE_NIGHT_COST,
            "night_enabled_stores_per_city": stores[stores["night_enabled"]].groupby("city").size().to_dict(),
            "launch_week": 9,
            "total_nights_since_launch": 56,
        },
        "cube_cols": [
            "city", "hour_band", "week", "group", "is_night", "since_launch",
            "orders", "gmv", "discount", "delivery_fee", "net_rev", "rider_cost",
            "var_cm", "on_time_orders", "refund_amt", "refund_orders", "uniq_cust", "rep_cust"
        ],
        "cube": cube_records,
        "store_cols": [
            "store_id", "city", "period", "group", "night_enabled",
            "orders", "gmv", "net_rev", "rider_cost", "var_cm", "on_time_orders", "refund_amt"
        ],
        "store_cube": store_records,
        "night_repeat_exact": cust_repeat_summary,
        "m1": m1,
        "m2": m2,
        "m3": m3,
        "m4": m4,
        "bonus": bonus,
        "forecast_history": hist[["order_date", "orders", "fitted"]].to_dict(orient="records"),
        "forecast_future": fut[["order_date", "forecast_orders", "ci95_low", "ci95_high"]].to_dict(orient="records"),
    }

    with open(OUT_DIR / "dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(bundle, f, separators=(",", ":"))
    print(f"Saved outputs/dashboard_data.json ({(OUT_DIR / 'dashboard_data.json').stat().st_size / 1024:.1f} KB, {len(cube_records)} cube rows)")


if __name__ == "__main__":
    make_charts()
    build_dashboard_cube()
