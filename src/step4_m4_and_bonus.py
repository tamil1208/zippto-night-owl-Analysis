"""
Step 4: M4 A/B Experiment Readout + Bonus Analyses (Spillover & 4-Week Forecast)

Zero dependency on scipy/statsmodels: implements exact mathematical CDFs
(normal via math.erf, chi-square via incomplete gamma, Student-t via
regularized incomplete beta) verified against textbook constants.
"""

from pathlib import Path
import json
import math
import pandas as pd
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
OUT_DIR = PROJECT_DIR / "outputs"


# =============================================================================
# EXACT STATISTICAL HELPERS (Pure Python stdlib + NumPy)
# =============================================================================
def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def norm_p_two_sided(z: float) -> float:
    return 2.0 * (1.0 - norm_cdf(abs(z)))


def _gammainc_lower_series(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x) via series expansion."""
    if x <= 0:
        return 0.0
    gln = math.lgamma(a)
    ap = a
    term = 1.0 / a
    total = term
    for _ in range(300):
        ap += 1.0
        term *= x / ap
        total += term
        if abs(term) < abs(total) * 1e-14:
            break
    return total * math.exp(-x + a * math.log(x) - gln)


def _gammainc_upper_cf(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x) via Lentz continued fraction."""
    gln = math.lgamma(a)
    fpmin = 1e-300
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b if abs(b) > fpmin else 1.0 / fpmin
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(x: float, df: int) -> float:
    """Upper-tail p-value P(Chi2_df >= x)."""
    if x <= 0:
        return 1.0
    a = df / 2.0
    xx = x / 2.0
    if xx < a + 1.0:
        return max(0.0, min(1.0, 1.0 - _gammainc_lower_series(a, xx)))
    return max(0.0, min(1.0, _gammainc_upper_cf(a, xx)))


def _betacf(a: float, b: float, x: float) -> float:
    fpmin = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_p_two_sided(t_stat: float, df: float) -> float:
    """Exact two-sided p-value for Student's t distribution."""
    x = df / (df + t_stat * t_stat)
    return betainc(df / 2.0, 0.5, x)


def two_prop_test(x_treat: int, n_treat: int, x_ctrl: int, n_ctrl: int) -> dict:
    p_t = x_treat / n_treat
    p_c = x_ctrl / n_ctrl
    diff = p_t - p_c
    # Pooled SE for hypothesis test
    p_pool = (x_treat + x_ctrl) / (n_treat + n_ctrl)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_treat + 1.0 / n_ctrl))
    z = diff / se_pool if se_pool > 0 else 0.0
    p_val = norm_p_two_sided(z)
    # Unpooled SE for 95% CI
    se_unpool = math.sqrt(p_t * (1.0 - p_t) / n_treat + p_c * (1.0 - p_c) / n_ctrl)
    ci_low = diff - 1.959964 * se_unpool
    ci_high = diff + 1.959964 * se_unpool
    rel_lift = (p_t / p_c - 1.0) * 100.0 if p_c > 0 else None
    return {
        "treatment_n": int(n_treat),
        "control_n": int(n_ctrl),
        "treatment_mean": round(p_t, 6),
        "control_mean": round(p_c, 6),
        "abs_diff": round(diff, 6),
        "rel_lift_pct": round(rel_lift, 2) if rel_lift is not None else None,
        "se": round(se_unpool, 6),
        "stat": round(z, 4),
        "p_value": float(f"{p_val:.4e}"),
        "ci95_low": round(ci_low, 6),
        "ci95_high": round(ci_high, 6),
        "significant_05": bool(p_val < 0.05),
    }


def welch_t_test(a_treat: np.ndarray, a_ctrl: np.ndarray) -> dict:
    a_treat = np.asarray(a_treat, dtype=float)
    a_ctrl = np.asarray(a_ctrl, dtype=float)
    n1, n2 = len(a_treat), len(a_ctrl)
    m1, m2 = float(a_treat.mean()), float(a_ctrl.mean())
    v1, v2 = float(a_treat.var(ddof=1)), float(a_ctrl.var(ddof=1))
    diff = m1 - m2
    se2 = v1 / n1 + v2 / n2
    se = math.sqrt(se2)
    t_stat = diff / se if se > 0 else 0.0
    df = (se2 * se2) / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1)) if se2 > 0 else 1.0
    p_val = t_p_two_sided(t_stat, df)
    z_crit = 1.959964  # df is huge (>10k), t_0.975 == z_0.975 to 4+ decimals
    ci_low = diff - z_crit * se
    ci_high = diff + z_crit * se
    rel_lift = (m1 / m2 - 1.0) * 100.0 if m2 != 0 else None
    return {
        "treatment_n": int(n1),
        "control_n": int(n2),
        "treatment_mean": round(m1, 5),
        "control_mean": round(m2, 5),
        "abs_diff": round(diff, 5),
        "rel_lift_pct": round(rel_lift, 2) if rel_lift is not None else None,
        "se": round(se, 5),
        "stat": round(t_stat, 4),
        "df": round(df, 1),
        "p_value": float(f"{p_val:.4e}"),
        "ci95_low": round(ci_low, 5),
        "ci95_high": round(ci_high, 5),
        "significant_05": bool(p_val < 0.05),
    }


def chi2_independence(table: np.ndarray) -> dict:
    obs = np.asarray(table, dtype=float)
    row_sums = obs.sum(axis=1, keepdims=True)
    col_sums = obs.sum(axis=0, keepdims=True)
    total = obs.sum()
    exp = row_sums @ col_sums / total
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    df = (obs.shape[0] - 1) * (obs.shape[1] - 1)
    p = chi2_sf(chi2, df)
    return {"chi2": round(chi2, 4), "df": int(df), "p_value": float(f"{p:.4e}"), "balanced": bool(p >= 0.05)}


def main():
    # Self-check statistical helpers against known textbook values
    assert abs(norm_cdf(1.959964) - 0.975) < 1e-6
    assert abs(chi2_sf(3.841459, 1) - 0.05) < 1e-5
    assert abs(t_p_two_sided(1.96, 100000) - 0.05) < 1e-3

    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cs = json.load(f)
    GM_RATE = cs["gross_margin_on_goods"]
    PKG_COST = cs["packaging_cost_per_order"]
    STORE_NIGHT_COST = cs["night_store_cost_per_store_per_night_inr"]

    orders = pd.read_csv(OUT_DIR / "cleaned_delivered_orders.csv")
    customers = pd.read_csv(DATA_DIR / "customers.csv")
    exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
    stores = pd.read_csv(DATA_DIR / "stores.csv")

    users = customers.merge(exp, on="customer_id", how="inner")
    assert len(users) == 42000
    users["signup_days"] = (pd.to_datetime(users["signup_date"]) - pd.Timestamp("2025-06-30")).dt.days

    # Compute order-level economics
    orders["net_revenue"] = GM_RATE * (orders["gmv"] - orders["discount"]) + orders["delivery_fee"]
    orders["var_cm"] = orders["net_revenue"] - orders["rider_cost_per_order"] - PKG_COST
    orders["net_gmv"] = orders["gmv"] - orders["refund_amount"]

    pre = orders[orders["since_launch"] == False].copy()
    sl = orders[orders["since_launch"] == True].copy()
    sl_night = sl[sl["is_night"] == True].copy()
    sl_day = sl[sl["is_night"] == False].copy()

    # =========================================================================
    # 1. RANDOMIZATION & BALANCE CHECKS
    # =========================================================================
    print("=== M4.1: RANDOMIZATION CHECKS ===")
    n_fd = int((users["experiment_group"] == "free_delivery").sum())
    n_ctrl = int((users["experiment_group"] == "control").sum())
    n_tot = n_fd + n_ctrl
    expected_half = n_tot / 2.0
    srm_chi2 = (n_fd - expected_half) ** 2 / expected_half + (n_ctrl - expected_half) ** 2 / expected_half
    srm_p = chi2_sf(srm_chi2, 1)
    srm_check = {
        "free_delivery_n": n_fd,
        "control_n": n_ctrl,
        "total_n": n_tot,
        "free_delivery_share_pct": round(100.0 * n_fd / n_tot, 3),
        "chi2": round(srm_chi2, 4),
        "p_value": round(srm_p, 4),
        "passed": bool(srm_p >= 0.05),
    }
    print(f"  SRM Check: FD={n_fd:,} ({srm_check['free_delivery_share_pct']}%), CTRL={n_ctrl:,}, chi2={srm_chi2:.4f}, p={srm_p:.4f} -> {'PASS' if srm_check['passed'] else 'FAIL'}")

    # City balance
    city_ct = pd.crosstab(users["city"], users["experiment_group"])
    city_bal = chi2_independence(city_ct.values)
    city_bal["table"] = city_ct.to_dict()
    print(f"  City balance: chi2={city_bal['chi2']}, df={city_bal['df']}, p={city_bal['p_value']} -> {'PASS' if city_bal['balanced'] else 'FAIL'}")

    # Signup date balance
    fd_sd = users.loc[users["experiment_group"] == "free_delivery", "signup_days"].values
    ct_sd = users.loc[users["experiment_group"] == "control", "signup_days"].values
    signup_bal = welch_t_test(fd_sd, ct_sd)
    print(f"  Signup tenure balance (days): diff={signup_bal['abs_diff']}, p={signup_bal['p_value']} -> {'PASS' if not signup_bal['significant_05'] else 'FAIL'}")

    # Pre-launch (W1-W8) A/A balance check (orders per user, conversion, AOV, var CM/user)
    pre_u = pre.groupby("customer_id").agg(
        pre_orders=("order_id", "count"),
        pre_gmv=("gmv", "sum"),
        pre_var_cm=("var_cm", "sum"),
    ).reset_index()
    u_pre = users.merge(pre_u, on="customer_id", how="left").fillna({"pre_orders": 0, "pre_gmv": 0.0, "pre_var_cm": 0.0})
    u_pre["pre_active"] = (u_pre["pre_orders"] > 0).astype(int)

    fd_p = u_pre[u_pre["experiment_group"] == "free_delivery"]
    ct_p = u_pre[u_pre["experiment_group"] == "control"]

    pre_aa = {
        "pre_orders_per_user": welch_t_test(fd_p["pre_orders"], ct_p["pre_orders"]),
        "pre_active_rate": two_prop_test(int(fd_p["pre_active"].sum()), len(fd_p), int(ct_p["pre_active"].sum()), len(ct_p)),
        "pre_gmv_per_user": welch_t_test(fd_p["pre_gmv"], ct_p["pre_gmv"]),
        "pre_var_cm_per_user": welch_t_test(fd_p["pre_var_cm"], ct_p["pre_var_cm"]),
        "pre_order_aov": welch_t_test(
            pre.loc[pre["experiment_group"] == "free_delivery", "gmv"],
            pre.loc[pre["experiment_group"] == "control", "gmv"],
        ),
        "pre_order_on_time": two_prop_test(
            int(pre.loc[pre["experiment_group"] == "free_delivery", "on_time"].sum()),
            int((pre["experiment_group"] == "free_delivery").sum()),
            int(pre.loc[pre["experiment_group"] == "control", "on_time"].sum()),
            int((pre["experiment_group"] == "control").sum()),
        ),
    }
    print("  Pre-launch A/A Check (W1-W8):")
    for k, v in pre_aa.items():
        print(f"    {k:24s}: FD={v['treatment_mean']} vs CTRL={v['control_mean']}, lift={v['rel_lift_pct']}%, p={v['p_value']}")

    # =========================================================================
    # 2. PRIMARY EXPERIMENT READOUT (SINCE LAUNCH: W9-W16)
    # =========================================================================
    print("\n=== M4.2: PRIMARY EXPERIMENT READOUT (SINCE LAUNCH: W9-W16) ===")
    night_u = sl_night.groupby("customer_id").agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_discount=("discount", "sum"),
        night_fee=("delivery_fee", "sum"),
        night_net_rev=("net_revenue", "sum"),
        night_var_cm=("var_cm", "sum"),
        night_refund=("refund_amount", "sum"),
    ).reset_index()

    day_u = sl_day.groupby("customer_id").agg(
        day_orders=("order_id", "count"),
        day_gmv=("gmv", "sum"),
        day_var_cm=("var_cm", "sum"),
    ).reset_index()

    u_exp = users.merge(night_u, on="customer_id", how="left").merge(day_u, on="customer_id", how="left")
    fill_cols = ["night_orders", "night_gmv", "night_discount", "night_fee", "night_net_rev", "night_var_cm", "night_refund", "day_orders", "day_gmv", "day_var_cm"]
    u_exp[fill_cols] = u_exp[fill_cols].fillna(0.0)
    u_exp["night_converted"] = (u_exp["night_orders"] >= 1).astype(int)
    u_exp["night_repeat_all_users"] = (u_exp["night_orders"] >= 2).astype(int)
    u_exp["total_orders"] = u_exp["night_orders"] + u_exp["day_orders"]
    u_exp["total_var_cm"] = u_exp["night_var_cm"] + u_exp["day_var_cm"]

    fd_u = u_exp[u_exp["experiment_group"] == "free_delivery"]
    ct_u = u_exp[u_exp["experiment_group"] == "control"]

    fd_buyers = fd_u[fd_u["night_converted"] == 1]
    ct_buyers = ct_u[ct_u["night_converted"] == 1]

    fd_n_ord = sl_night[sl_night["experiment_group"] == "free_delivery"]
    ct_n_ord = sl_night[sl_night["experiment_group"] == "control"]

    primary = {
        "night_conversion_rate": two_prop_test(int(fd_u["night_converted"].sum()), len(fd_u), int(ct_u["night_converted"].sum()), len(ct_u)),
        "night_orders_per_assigned_user": welch_t_test(fd_u["night_orders"], ct_u["night_orders"]),
        "night_orders_per_night_buyer": welch_t_test(fd_buyers["night_orders"], ct_buyers["night_orders"]),
        "night_repeat_rate_among_buyers": two_prop_test(int((fd_buyers["night_orders"] >= 2).sum()), len(fd_buyers), int((ct_buyers["night_orders"] >= 2).sum()), len(ct_buyers)),
        "night_aov_per_order": welch_t_test(fd_n_ord["gmv"], ct_n_ord["gmv"]),
        "night_net_rev_per_order": welch_t_test(fd_n_ord["net_revenue"], ct_n_ord["net_revenue"]),
        "night_var_cm_per_order": welch_t_test(fd_n_ord["var_cm"], ct_n_ord["var_cm"]),
        "night_var_cm_per_assigned_user": welch_t_test(fd_u["night_var_cm"], ct_u["night_var_cm"]),
        "night_gmv_per_assigned_user": welch_t_test(fd_u["night_gmv"], ct_u["night_gmv"]),
        "night_on_time_rate": two_prop_test(int(fd_n_ord["on_time"].sum()), len(fd_n_ord), int(ct_n_ord["on_time"].sum()), len(ct_n_ord)),
        "night_refund_ord_rate": two_prop_test(int(fd_n_ord["is_refunded"].sum()), len(fd_n_ord), int(ct_n_ord["is_refunded"].sum()), len(ct_n_ord)),
        "night_promo_usage_rate": two_prop_test(int(fd_n_ord["promo_code"].notna().sum()), len(fd_n_ord), int(ct_n_ord["promo_code"].notna().sum()), len(ct_n_ord)),
        "day_orders_per_assigned_user": welch_t_test(fd_u["day_orders"], ct_u["day_orders"]),
        "day_var_cm_per_assigned_user": welch_t_test(fd_u["day_var_cm"], ct_u["day_var_cm"]),
        "total_orders_per_assigned_user": welch_t_test(fd_u["total_orders"], ct_u["total_orders"]),
        "total_var_cm_per_assigned_user": welch_t_test(fd_u["total_var_cm"], ct_u["total_var_cm"]),
    }

    for k, v in primary.items():
        print(f"  {k:32s}: FD={v['treatment_mean']} | CTRL={v['control_mean']} | diff={v['abs_diff']} | lift={v['rel_lift_pct']}% | CI95=[{v['ci95_low']}, {v['ci95_high']}] | p={v['p_value']}")

    # Financial impact of rolling out free delivery to ALL users vs NO users (charge ₹25)
    incremental_night_var_cm_total = (fd_u["night_var_cm"].mean() - ct_u["night_var_cm"].mean()) * n_fd
    incremental_day_var_cm_total = (fd_u["day_var_cm"].mean() - ct_u["day_var_cm"].mean()) * n_fd
    incremental_night_orders_total = (fd_u["night_orders"].mean() - ct_u["night_orders"].mean()) * n_fd
    print(f"\n  TOTAL 8-WEEK INCREMENTAL IMPACT OF FREE DELIVERY (on the {n_fd:,} treated users):")
    print(f"    Incremental night orders:      {incremental_night_orders_total:,.1f}")
    print(f"    Incremental night var CM:      INR {incremental_night_var_cm_total:,.2f}")
    print(f"    Incremental day var CM:        INR {incremental_day_var_cm_total:,.2f}")
    print(f"    Total incremental var CM:      INR {incremental_night_var_cm_total + incremental_day_var_cm_total:,.2f}")

    # Extrapolated to 100% rollout vs 0% rollout (8 weeks)
    full_rollout_night_diff = (fd_u["night_var_cm"].mean() - ct_u["night_var_cm"].mean()) * n_tot
    print(f"    Full-base 8-wk night var CM diff (100% FD vs 0% FD): INR {full_rollout_night_diff:,.2f}")

    # City-level experiment heterogeneity
    city_exp = []
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        uc = u_exp[u_exp["city"] == city]
        fc = uc[uc["experiment_group"] == "free_delivery"]
        cc = uc[uc["experiment_group"] == "control"]
        res_conv = two_prop_test(int(fc["night_converted"].sum()), len(fc), int(cc["night_converted"].sum()), len(cc))
        res_opau = welch_t_test(fc["night_orders"], cc["night_orders"])
        res_vcm = welch_t_test(fc["night_var_cm"], cc["night_var_cm"])
        res_aov = welch_t_test(
            sl_night[(sl_night["city"] == city) & (sl_night["experiment_group"] == "free_delivery")]["gmv"],
            sl_night[(sl_night["city"] == city) & (sl_night["experiment_group"] == "control")]["gmv"],
        )
        city_exp.append({
            "city": city,
            "fd_users": len(fc),
            "ctrl_users": len(cc),
            "conv_lift_pct": res_conv["rel_lift_pct"],
            "conv_p": res_conv["p_value"],
            "orders_per_user_fd": res_opau["treatment_mean"],
            "orders_per_user_ctrl": res_opau["control_mean"],
            "orders_lift_pct": res_opau["rel_lift_pct"],
            "orders_p": res_opau["p_value"],
            "aov_fd": res_aov["treatment_mean"],
            "aov_ctrl": res_aov["control_mean"],
            "aov_lift_pct": res_aov["rel_lift_pct"],
            "var_cm_per_user_diff": res_vcm["abs_diff"],
            "var_cm_per_user_lift_pct": res_vcm["rel_lift_pct"],
            "var_cm_p": res_vcm["p_value"],
        })
    print("\n=== M4.3: EXPERIMENT HETEROGENEITY BY CITY ===")
    print(pd.DataFrame(city_exp).to_string(index=False))

    # =========================================================================
    # 3. NOVELTY EFFECT ANALYSIS (WEEKS 9 TO 16)
    # =========================================================================
    print("\n=== M4.4: NOVELTY EFFECT ANALYSIS (W9-W16) ===")
    weekly_rows = []
    for w in range(9, 17):
        w_n = sl_night[sl_night["week_num"] == w]
        w_u = w_n.groupby("customer_id").agg(
            n_ord=("order_id", "count"),
            n_vcm=("var_cm", "sum"),
            n_gmv=("gmv", "sum"),
        ).reset_index()
        uw = users[["customer_id", "experiment_group"]].merge(w_u, on="customer_id", how="left").fillna(0.0)
        uw["conv"] = (uw["n_ord"] >= 1).astype(int)
        fw = uw[uw["experiment_group"] == "free_delivery"]
        cw = uw[uw["experiment_group"] == "control"]

        t_ord = welch_t_test(fw["n_ord"], cw["n_ord"])
        t_conv = two_prop_test(int(fw["conv"].sum()), len(fw), int(cw["conv"].sum()), len(cw))
        t_vcm = welch_t_test(fw["n_vcm"], cw["n_vcm"])
        t_aov = welch_t_test(
            w_n[w_n["experiment_group"] == "free_delivery"]["gmv"],
            w_n[w_n["experiment_group"] == "control"]["gmv"],
        )
        weekly_rows.append({
            "week_num": w,
            "week_since_launch": w - 8,
            "orders_fd": int(fw["n_ord"].sum()),
            "orders_ctrl": int(cw["n_ord"].sum()),
            "total_night_orders": int(len(w_n)),
            "opau_fd": t_ord["treatment_mean"],
            "opau_ctrl": t_ord["control_mean"],
            "opau_lift_pct": t_ord["rel_lift_pct"],
            "opau_diff": t_ord["abs_diff"],
            "opau_ci_low": t_ord["ci95_low"],
            "opau_ci_high": t_ord["ci95_high"],
            "opau_p": t_ord["p_value"],
            "conv_fd_pct": round(100.0 * t_conv["treatment_mean"], 2),
            "conv_ctrl_pct": round(100.0 * t_conv["control_mean"], 2),
            "conv_lift_pct": t_conv["rel_lift_pct"],
            "aov_fd": t_aov["treatment_mean"],
            "aov_ctrl": t_aov["control_mean"],
            "vcm_per_user_fd": t_vcm["treatment_mean"],
            "vcm_per_user_ctrl": t_vcm["control_mean"],
            "vcm_diff": t_vcm["abs_diff"],
        })
    wk_df = pd.DataFrame(weekly_rows)
    print(wk_df[[
        "week_num", "total_night_orders", "opau_fd", "opau_ctrl", "opau_lift_pct",
        "conv_fd_pct", "conv_ctrl_pct", "conv_lift_pct", "vcm_diff", "opau_p"
    ]].to_string(index=False))

    # Linear regression slope on weekly orders lift % (weeks 1..8 post launch)
    x = wk_df["week_since_launch"].values.astype(float)
    y = wk_df["opau_lift_pct"].values.astype(float)
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    resid = y - y_hat
    ss_res = float((resid ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    se_slope = math.sqrt((ss_res / (len(x) - 2)) / float(((x - x.mean()) ** 2).sum()))
    t_slope = slope / se_slope
    p_slope = t_p_two_sided(t_slope, len(x) - 2)
    novelty_trend = {
        "slope_pct_pts_per_week": round(float(slope), 3),
        "intercept_pct": round(float(intercept), 3),
        "r_squared": round(float(r2), 4),
        "t_stat": round(float(t_slope), 4),
        "p_value": float(f"{p_slope:.4e}"),
        "early_w9_w10_avg_lift_pct": round(float(wk_df[wk_df["week_num"].isin([9, 10])]["opau_lift_pct"].mean()), 2),
        "mid_w11_w13_avg_lift_pct": round(float(wk_df[wk_df["week_num"].isin([11, 12, 13])]["opau_lift_pct"].mean()), 2),
        "late_w14_w16_avg_lift_pct": round(float(wk_df[wk_df["week_num"].isin([14, 15, 16])]["opau_lift_pct"].mean()), 2),
    }
    print(f"  Novelty linear trend on % lift: slope={novelty_trend['slope_pct_pts_per_week']} pp/wk, R2={novelty_trend['r_squared']}, p={novelty_trend['p_value']}")
    print(f"  Early (W9-10)={novelty_trend['early_w9_w10_avg_lift_pct']}% -> Mid (W11-13)={novelty_trend['mid_w11_w13_avg_lift_pct']}% -> Late (W14-16)={novelty_trend['late_w14_w16_avg_lift_pct']}%")

    # =========================================================================
    # 4. BONUS 1: DO NIGHT USERS ORDER MORE DURING THE DAY TOO? (NAIVE vs DiD!)
    # =========================================================================
    print("\n=== BONUS 1: DO NIGHT USERS ORDER MORE DURING THE DAY TOO? ===")
    pre_day_u = pre.groupby("customer_id").agg(pre_day_orders=("order_id", "count"), pre_day_gmv=("gmv", "sum")).reset_index()
    u_spill = u_exp.merge(pre_day_u, on="customer_id", how="left").fillna({"pre_day_orders": 0, "pre_day_gmv": 0.0})
    u_spill["delta_day_orders"] = u_spill["day_orders"] - u_spill["pre_day_orders"]
    u_spill["delta_day_gmv"] = u_spill["day_gmv"] - u_spill["pre_day_gmv"]

    nu = u_spill[u_spill["night_converted"] == 1]
    nnu = u_spill[u_spill["night_converted"] == 0]

    naive_day_ord = welch_t_test(nu["day_orders"], nnu["day_orders"])
    pre_day_ord_diff = welch_t_test(nu["pre_day_orders"], nnu["pre_day_orders"])
    did_day_ord = welch_t_test(nu["delta_day_orders"], nnu["delta_day_orders"])
    did_day_gmv = welch_t_test(nu["delta_day_gmv"], nnu["delta_day_gmv"])

    # Also check by frequency bucket (0, 1, 2-3, 4+ night orders)
    def nbucket(n):
        if n == 0:
            return "0 night orders"
        elif n == 1:
            return "1 night order"
        elif n <= 3:
            return "2-3 night orders"
        else:
            return "4+ night orders"
    u_spill["night_bucket"] = u_spill["night_orders"].apply(nbucket)
    bucket_summary = u_spill.groupby("night_bucket").agg(
        users=("customer_id", "count"),
        pre_day_orders_per_user=("pre_day_orders", "mean"),
        post_day_orders_per_user=("day_orders", "mean"),
        delta_day_orders=("delta_day_orders", "mean"),
        post_day_gmv_per_user=("day_gmv", "mean"),
    ).reset_index()
    bucket_order = {"0 night orders": 0, "1 night order": 1, "2-3 night orders": 2, "4+ night orders": 3}
    bucket_summary = bucket_summary.sort_values("night_bucket", key=lambda s: s.map(bucket_order))
    print(bucket_summary.round(3).to_string(index=False))
    print(f"  Naive W9-16 day orders (Night vs Non-night): {naive_day_ord['treatment_mean']} vs {naive_day_ord['control_mean']} (diff={naive_day_ord['abs_diff']}, +{naive_day_ord['rel_lift_pct']}%, p={naive_day_ord['p_value']})")
    print(f"  Pre-launch W1-8 day orders (SELECTION CHECK): {pre_day_ord_diff['treatment_mean']} vs {pre_day_ord_diff['control_mean']} (diff={pre_day_ord_diff['abs_diff']}, +{pre_day_ord_diff['rel_lift_pct']}%, p={pre_day_ord_diff['p_value']})")
    print(f"  DiD change in day orders (W9-16 minus W1-8):  {did_day_ord['treatment_mean']} vs {did_day_ord['control_mean']} (DiD={did_day_ord['abs_diff']}, p={did_day_ord['p_value']})")

    bonus_spillover = {
        "naive_post_day_orders": naive_day_ord,
        "pre_launch_day_orders_selection_check": pre_day_ord_diff,
        "did_day_orders_change": did_day_ord,
        "did_day_gmv_change": did_day_gmv,
        "by_night_order_bucket": bucket_summary.round(4).to_dict(orient="records"),
    }

    # =========================================================================
    # 5. BONUS 2: 4-WEEK NIGHT DEMAND FORECAST (WEEKS 17-20)
    # =========================================================================
    print("\n=== BONUS 2: 4-WEEK NIGHT DEMAND FORECAST (W17-W20) ===")
    daily_night = sl_night.groupby("order_date").size().reset_index(name="orders")
    all_dates = pd.date_range("2026-09-28", "2026-11-22", freq="D")
    daily_night["order_date"] = pd.to_datetime(daily_night["order_date"])
    daily_night = pd.DataFrame({"order_date": all_dates}).merge(daily_night, on="order_date", how="left").fillna({"orders": 0})
    daily_night["t"] = np.arange(len(daily_night))  # 0..55
    daily_night["dow"] = daily_night["order_date"].dt.dayofweek  # 0=Mon..6=Sun

    # Backtest on last 14 days (W15-W16) using first 42 days (W9-W14)
    def fit_trend_dow(df_train: pd.DataFrame):
        t = df_train["t"].values.astype(float)
        y = df_train["orders"].values.astype(float)
        # Design matrix: intercept + linear trend + 6 day-of-week dummies (Mon baseline)
        X = np.zeros((len(df_train), 8))
        X[:, 0] = 1.0
        X[:, 1] = t
        for d in range(1, 7):
            X[:, 1 + d] = (df_train["dow"].values == d).astype(float)
        beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        sigma = float(np.std(resid, ddof=8))
        return beta, sigma

    def predict_trend_dow(beta, df_future: pd.DataFrame):
        X = np.zeros((len(df_future), 8))
        X[:, 0] = 1.0
        X[:, 1] = df_future["t"].values.astype(float)
        for d in range(1, 7):
            X[:, 1 + d] = (df_future["dow"].values == d).astype(float)
        return X @ beta

    train_bt = daily_night.iloc[:42]
    test_bt = daily_night.iloc[42:]
    beta_bt, _ = fit_trend_dow(train_bt)
    pred_bt = predict_trend_dow(beta_bt, test_bt)
    bt_mape = float(np.mean(np.abs(test_bt["orders"].values - pred_bt) / test_bt["orders"].values) * 100.0)
    bt_rmse = float(np.sqrt(np.mean((test_bt["orders"].values - pred_bt) ** 2)))
    bt_mae = float(np.mean(np.abs(test_bt["orders"].values - pred_bt)))

    # Fit on full 56 days to forecast next 28 days (W17-W20: 2026-11-23 to 2026-12-20)
    beta_full, sigma_full = fit_trend_dow(daily_night)
    future_dates = pd.date_range("2026-11-23", "2026-12-20", freq="D")
    future_df = pd.DataFrame({
        "order_date": future_dates,
        "t": np.arange(56, 84),
        "dow": future_dates.dayofweek,
        "week_num": 17 + (np.arange(28) // 7),
    })
    future_df["forecast_orders"] = predict_trend_dow(beta_full, future_df)
    future_df["ci80_low"] = np.maximum(0, future_df["forecast_orders"] - 1.2816 * sigma_full)
    future_df["ci80_high"] = future_df["forecast_orders"] + 1.2816 * sigma_full
    future_df["ci95_low"] = np.maximum(0, future_df["forecast_orders"] - 1.96 * sigma_full)
    future_df["ci95_high"] = future_df["forecast_orders"] + 1.96 * sigma_full

    # Also compute a flat/steady-state scenario (mean of W13-W16) because growth may flatten if novelty fades!
    steady_daily_avg = float(daily_night.iloc[28:]["orders"].mean())
    avg_var_cm_po = float(sl_night["var_cm"].mean())
    weekly_fixed_cost = 16 * 7 * STORE_NIGHT_COST  # 257,600 per week

    wk_forecast = future_df.groupby("week_num").agg(
        start_date=("order_date", lambda s: s.min().strftime("%Y-%m-%d")),
        end_date=("order_date", lambda s: s.max().strftime("%Y-%m-%d")),
        forecast_orders=("forecast_orders", "sum"),
        ci95_low=("forecast_orders", lambda s: s.sum() - 1.96 * sigma_full * math.sqrt(7)),
        ci95_high=("forecast_orders", lambda s: s.sum() + 1.96 * sigma_full * math.sqrt(7)),
    ).reset_index()
    wk_forecast["forecast_orders"] = wk_forecast["forecast_orders"].round(0).astype(int)
    wk_forecast["ci95_low"] = wk_forecast["ci95_low"].round(0).astype(int)
    wk_forecast["ci95_high"] = wk_forecast["ci95_high"].round(0).astype(int)
    wk_forecast["projected_cm_trend"] = (wk_forecast["forecast_orders"] * avg_var_cm_po - weekly_fixed_cost).round(2)
    wk_forecast["projected_cm_per_order"] = (wk_forecast["projected_cm_trend"] / wk_forecast["forecast_orders"]).round(2)
    wk_forecast["steady_state_orders"] = int(round(steady_daily_avg * 7))

    print(f"  Backtest (W15-W16 holdout): MAPE={bt_mape:.2f}%, MAE={bt_mae:.1f} orders/day, RMSE={bt_rmse:.1f}")
    print(f"  Full-model daily linear trend: {beta_full[1]:+.2f} orders/day ({beta_full[1]*7:+.1f} orders/week)")
    print(f"  Day-of-week effects vs Mon: " + ", ".join([f"{d}:{beta_full[1+i]:+.1f}" for i, d in enumerate(["Tue","Wed","Thu","Fri","Sat","Sun"], 1)]))
    print(wk_forecast.to_string(index=False))

    # Save forecast CSVs
    daily_out = daily_night.copy()
    daily_out["order_date"] = daily_out["order_date"].dt.strftime("%Y-%m-%d")
    daily_out["fitted"] = predict_trend_dow(beta_full, daily_night).round(2)
    daily_out.to_csv(OUT_DIR / "bonus_daily_night_history.csv", index=False)

    fut_out = future_df.copy()
    fut_out["order_date"] = fut_out["order_date"].dt.strftime("%Y-%m-%d")
    fut_out.round(2).to_csv(OUT_DIR / "bonus_daily_night_forecast.csv", index=False)
    wk_forecast.to_csv(OUT_DIR / "bonus_weekly_night_forecast.csv", index=False)
    wk_df.to_csv(OUT_DIR / "m4_weekly_novelty.csv", index=False)

    # Save all M4 + Bonus JSON
    m4_out = {
        "randomization_checks": {
            "srm": srm_check,
            "city_balance": city_bal,
            "signup_tenure_balance": signup_bal,
            "pre_launch_aa": pre_aa,
        },
        "primary_metrics": primary,
        "incremental_8wk_impact": {
            "treated_users": n_fd,
            "incremental_night_orders": round(incremental_night_orders_total, 1),
            "incremental_night_var_cm_inr": round(incremental_night_var_cm_total, 2),
            "incremental_day_var_cm_inr": round(incremental_day_var_cm_total, 2),
            "total_incremental_var_cm_inr": round(incremental_night_var_cm_total + incremental_day_var_cm_total, 2),
            "full_base_night_var_cm_diff_inr": round(full_rollout_night_diff, 2),
        },
        "by_city": city_exp,
        "weekly_novelty": weekly_rows,
        "novelty_trend": novelty_trend,
    }
    with open(OUT_DIR / "m4_experiment.json", "w", encoding="utf-8") as f:
        json.dump(m4_out, f, indent=2)

    bonus_out = {
        "day_order_spillover": bonus_spillover,
        "night_demand_forecast": {
            "model": "OLS Linear Trend + Day-of-Week Seasonality (trained on 56 nights, W9-W16)",
            "backtest_window": "W15-W16 (14 days holdout)",
            "backtest_mape_pct": round(bt_mape, 2),
            "backtest_mae": round(bt_mae, 2),
            "backtest_rmse": round(bt_rmse, 2),
            "daily_trend_slope": round(float(beta_full[1]), 3),
            "weekly_trend_slope": round(float(beta_full[1] * 7), 2),
            "residual_sigma_daily": round(sigma_full, 2),
            "dow_effects_vs_mon": {d: round(float(beta_full[1 + i]), 2) for i, d in enumerate(["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], 1)},
            "weekly_forecast": wk_forecast.to_dict(orient="records"),
        },
    }
    with open(OUT_DIR / "bonus_analyses.json", "w", encoding="utf-8") as f:
        json.dump(bonus_out, f, indent=2)

    print("\nSaved M4 & Bonus outputs successfully!")


if __name__ == "__main__":
    main()
