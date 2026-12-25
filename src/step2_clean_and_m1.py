"""
Step 2: Deep Edge-Case Audit, Data Cleaning Pipeline & SQLite Database Build (M1)

This script:
1. Loads raw CSVs from data/ (never modifying raw files).
2. Audits subtle edge cases (discount > gmv, gmv=1, refund matching, UTC->IST day/night shifts,
   experiment fee compliance, non-night-enabled store night orders, duplicates in test orders).
3. Executes a transparent, ordered cleaning pipeline with exact before/after counts.
4. Saves cleaned CSVs to outputs/cleaned_*.csv and builds outputs/zippto.db (SQLite)
   containing BOTH raw and cleaned tables for independent SQL verification.
5. Saves a structured M1 audit JSON to outputs/m1_audit.json.
"""

from pathlib import Path
import json
import sqlite3
import pandas as pd
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
OUT_DIR = PROJECT_DIR / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

LAUNCH_TS = pd.Timestamp("2026-09-28 00:00:00")  # IST naive after standardization


def parse_to_ist_naive(df: pd.DataFrame) -> pd.Series:
    """
    Convert mixed UTC ('legacy_pos', ending in 'Z') and IST ('app') timestamps
    into standardized IST naive pandas Timestamps.
    """
    is_utc = df["source_system"] == "legacy_pos"
    ts_ist = pd.Series(pd.NaT, index=df.index, dtype="datetime64[us]")

    # Parse UTC timestamps, convert to Asia/Kolkata (+05:30), then drop tz info
    utc_parsed = pd.to_datetime(df.loc[is_utc, "created_at"], utc=True, format="ISO8601")
    ts_ist.loc[is_utc] = utc_parsed.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None).astype("datetime64[us]")

    # Parse IST timestamps directly
    ist_parsed = pd.to_datetime(df.loc[~is_utc, "created_at"], format="ISO8601")
    ts_ist.loc[~is_utc] = ist_parsed.astype("datetime64[us]")

    return ts_ist


def main():
    print("Loading raw datasets...")
    raw_orders = pd.read_csv(DATA_DIR / "orders.csv", low_memory=False)
    customers = pd.read_csv(DATA_DIR / "customers.csv")
    stores = pd.read_csv(DATA_DIR / "stores.csv")
    riders = pd.read_csv(DATA_DIR / "riders.csv")
    exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
    rider_costs = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")
    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    n_raw = len(raw_orders)
    print(f"Raw orders rows: {n_raw:,}")

    # --- STEP 1: Raw flag checks (before any drops) ---
    n_raw_utc = int((raw_orders["source_system"] == "legacy_pos").sum())
    n_raw_utc_z = int(raw_orders["created_at"].astype(str).str.endswith("Z").sum())
    assert n_raw_utc == n_raw_utc_z, "Mismatch between legacy_pos and trailing 'Z'"

    n_raw_test = int(raw_orders["is_test"].sum())
    n_raw_exact_dups = int(raw_orders.duplicated().sum())
    n_raw_order_id_dups = int(raw_orders.duplicated(subset=["order_id"]).sum())

    # Standardize city and timestamps on a working copy so we can measure impact at each stage
    df = raw_orders.copy()
    df["city_raw"] = df["city"]
    df["city_clean"] = df["city"].astype(str).str.strip().str.lower().map(CITY_MAP)
    assert df["city_clean"].isna().sum() == 0, f"Unmapped cities: {df[df['city_clean'].isna()]['city'].unique()}"

    # Track how many raw rows had non-canonical city spellings
    n_city_dirty_raw = int((df["city_raw"] != df["city_clean"]).sum())
    city_mapping_counts = (
        df.groupby(["city_raw", "city_clean"]).size().reset_index(name="row_count")
        .sort_values(["city_clean", "row_count"], ascending=[True, False])
    )
    print("\n=== CITY SPELLING STANDARDIZATION (RAW ROWS) ===")
    print(city_mapping_counts.to_string(index=False))
    print(f"Total raw rows with non-canonical city string: {n_city_dirty_raw:,}")

    # Parse timestamps: raw naive hour vs IST hour
    df["created_at_ist"] = parse_to_ist_naive(df)
    assert df["created_at_ist"].isna().sum() == 0, "NaT found after timestamp parsing!"

    # Check raw hour (if someone forgot to convert UTC -> IST)
    raw_hour_naive = pd.to_datetime(
        df["created_at"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False),
        format="ISO8601",
    ).dt.hour
    df["hour_ist"] = df["created_at_ist"].dt.hour
    df["is_night_ist"] = df["hour_ist"].isin([0, 1, 2, 3])
    raw_is_night_naive = raw_hour_naive.isin([0, 1, 2, 3])

    # Check UTC rows that change night/day classification after UTC->IST conversion
    utc_mask = df["source_system"] == "legacy_pos"
    utc_naive_night = (utc_mask & raw_is_night_naive).sum()
    utc_ist_night = (utc_mask & df["is_night_ist"]).sum()
    utc_flipped_to_night = int((utc_mask & (~raw_is_night_naive) & df["is_night_ist"]).sum())
    utc_flipped_to_day = int((utc_mask & raw_is_night_naive & (~df["is_night_ist"])).sum())
    print("\n=== UTC -> IST TIMEZONE CONVERSION IMPACT (RAW ROWS) ===")
    print(f"  Raw UTC rows (legacy_pos): {n_raw_utc:,}")
    print(f"  UTC rows misclassified as DAY before fix (actually NIGHT in IST): {utc_flipped_to_night:,}")
    print(f"  UTC rows misclassified as NIGHT before fix (actually DAY in IST): {utc_flipped_to_day:,}")
    print(f"  Total raw UTC rows flipping Day/Night: {utc_flipped_to_night + utc_flipped_to_day:,}")
    print(f"  Raw UTC night rows: naive={utc_naive_night:,} -> IST={utc_ist_night:,}")

    # Verify duplicate UTC/IST pairs truly represent the exact same timestamp
    dup_ids_all = df[df.duplicated(subset=["order_id"], keep=False)]["order_id"]
    dup_grp = df[df["order_id"].isin(dup_ids_all)]
    ts_diff_after_fix = int((dup_grp.groupby("order_id")["created_at_ist"].nunique() > 1).sum())
    city_diff_after_fix = int((dup_grp.groupby("order_id")["city_clean"].nunique() > 1).sum())
    print("\n=== VERIFYING DUPLICATE PAIRS AFTER NORMALIZATION ===")
    print(f"  Duplicate order_ids where created_at_ist STILL differs: {ts_diff_after_fix:,}")
    print(f"  Duplicate order_ids where city_clean STILL differs: {city_diff_after_fix:,}")
    # Check all other numeric/categorical columns among duplicates
    other_diffs = {}
    for c in ["customer_id", "store_id", "rider_id", "status", "gmv", "discount", "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test"]:
        nd = int((dup_grp.groupby("order_id")[c].nunique(dropna=False) > 1).sum())
        if nd > 0:
            other_diffs[c] = nd
    print(f"  Duplicate order_ids differing in any other field: {other_diffs}")

    # Check duplicates inside test orders specifically
    test_dups = int(df[df["is_test"]].duplicated(subset=["order_id"]).sum())
    print(f"  Duplicate order_ids among is_test==True rows: {test_dups:,}")

    # --- STEP 2: Ordered Cleaning Pipeline ---
    # Track counts step-by-step for M1 table
    # Order A: Deduplicate by order_id first, then remove test orders
    # (Let's prefer 'app' over 'legacy_pos' when keeping a duplicate, and canonical city - identical after fix!)
    df_sorted = df.sort_values(
        by=["order_id", "source_system"],
        ascending=[True, True],  # 'app' < 'legacy_pos', keeps app record when both exist
    )

    n_before_dedup = len(df_sorted)
    df_dedup = df_sorted.drop_duplicates(subset=["order_id"], keep="first").copy()
    n_dups_removed = n_before_dedup - len(df_dedup)
    print(f"\n=== CLEANING PIPELINE (DEDUP -> REMOVE TEST -> SPLIT STATUS) ===")
    print(f"  Stage 0 Raw rows:                    {n_raw:,}")
    print(f"  Stage 1 After dedup (order_id):      {len(df_dedup):,} (removed {n_dups_removed:,} duplicate rows)")

    # Breakdown of duplicates removed by status
    dup_removed_mask = df_sorted.duplicated(subset=["order_id"], keep="first")
    dup_by_status = df_sorted.loc[dup_removed_mask, "status"].value_counts().to_dict()
    dup_by_test = df_sorted.loc[dup_removed_mask, "is_test"].value_counts().to_dict()
    print(f"    Duplicates removed by status:      {dup_by_status}")
    print(f"    Duplicates removed by is_test:     {dup_by_test}")

    # Also check: duplicates removed if test orders were dropped first
    df_no_test_first = df_sorted[~df_sorted["is_test"]]
    n_dups_if_test_first = int(df_no_test_first.duplicated(subset=["order_id"]).sum())
    print(f"    (Check: duplicates removed if test dropped first: {n_dups_if_test_first:,})")

    # Remove test orders
    n_test_removed_after_dedup = int(df_dedup["is_test"].sum())
    df_valid = df_dedup[~df_dedup["is_test"]].copy()
    print(f"  Stage 2 After removing test orders:  {len(df_valid):,} (removed {n_test_removed_after_dedup:,} test rows)")

    # Split by status
    status_counts_after = df_valid["status"].value_counts().to_dict()
    print(f"  Status breakdown (deduped, non-test): {status_counts_after}")

    delivered = df_valid[df_valid["status"] == "DELIVERED"].copy()
    refunded = df_valid[df_valid["status"] == "REFUNDED"].copy()
    cancelled = df_valid[df_valid["status"] == "CANCELLED"].copy()

    # Link refunds to their parent DELIVERED order by stripping '-R'
    refunded["parent_order_id"] = refunded["order_id"].str.replace(r"-R$", "", regex=True)
    deliv_ids = set(delivered["order_id"])
    n_ref_matched = int(refunded["parent_order_id"].isin(deliv_ids).sum())
    n_ref_unmatched = int((~refunded["parent_order_id"].isin(deliv_ids)).sum())
    n_ref_unique_parents = int(refunded["parent_order_id"].nunique())
    print(f"\n=== REFUND LINKAGE AUDIT ===")
    print(f"  Unique deduped REFUNDED rows:        {len(refunded):,}")
    print(f"  Unique parent_order_ids:             {n_ref_unique_parents:,}")
    print(f"  Matched to DELIVERED parent order:   {n_ref_matched:,}")
    print(f"  Unmatched refunds:                   {n_ref_unmatched:,}")

    # Compare refund gmv, timestamp, city to parent delivered order
    ref_join = refunded.merge(
        delivered[["order_id", "gmv", "discount", "delivery_fee", "created_at_ist", "city_clean", "hour_ist", "is_night_ist", "store_id"]],
        left_on="parent_order_id",
        right_on="order_id",
        suffixes=("_ref", "_ord"),
        how="left",
    )
    ref_join["refund_abs_gmv"] = -ref_join["gmv_ref"]
    ref_join["gmv_ratio"] = ref_join["refund_abs_gmv"] / ref_join["gmv_ord"]
    ref_join["ts_diff_sec"] = (ref_join["created_at_ist_ref"] - ref_join["created_at_ist_ord"]).dt.total_seconds()
    ref_join["is_full_refund"] = np.isclose(ref_join["refund_abs_gmv"], ref_join["gmv_ord"], atol=0.02)
    print(f"  Full refunds (abs(ref)==ord GMV):    {int(ref_join['is_full_refund'].sum()):,}")
    print(f"  Partial refunds:                     {int((~ref_join['is_full_refund']).sum()):,}")
    print(f"  Refund GMV ratio (min/p50/max):      {ref_join['gmv_ratio'].min():.3f} / {ref_join['gmv_ratio'].median():.3f} / {ref_join['gmv_ratio'].max():.3f}")
    print(f"  Refund vs Order time diff (sec):     min={ref_join['ts_diff_sec'].min()}, max={ref_join['ts_diff_sec'].max()}")
    print(f"  Refund night vs parent order night mismatch: {int((ref_join['is_night_ist_ref'] != ref_join['is_night_ist_ord']).sum()):,}")

    # --- STEP 3: Edge-case checks on DELIVERED orders ---
    print("\n=== EDGE-CASE CHECKS ON CLEANED DELIVERED ORDERS ===")
    print(f"  Cleaned DELIVERED rows:              {len(delivered):,}")
    print(f"  Date range (IST):                    {delivered['created_at_ist'].min()} to {delivered['created_at_ist'].max()}")
    print(f"  Total calendar days:                 {(delivered['created_at_ist'].dt.normalize().nunique())} days")

    # Week numbering (16 weeks starting 2026-08-03 00:00 IST)
    start_date = pd.Timestamp("2026-08-03")
    delivered["order_date"] = delivered["created_at_ist"].dt.normalize()
    delivered["week_num"] = ((delivered["order_date"] - start_date).dt.days // 7) + 1
    delivered["since_launch"] = delivered["created_at_ist"] >= LAUNCH_TS
    delivered["period"] = np.where(delivered["is_night_ist"], "Night", "Day")

    print(f"  Week numbers range:                  {delivered['week_num'].min()} to {delivered['week_num'].max()}")
    print(f"  Pre-launch orders (W1-W8):           {int((~delivered['since_launch']).sum()):,}")
    print(f"  Since-launch orders (W9-W16):        {int(delivered['since_launch'].sum()):,}")
    print(f"  Pre-launch NIGHT orders (check!):    {int((~delivered['since_launch'] & delivered['is_night_ist']).sum()):,}")
    print(f"  Since-launch NIGHT orders:           {int((delivered['since_launch'] & delivered['is_night_ist']).sum()):,}")

    # Check discount > gmv
    disc_gt = delivered[delivered["discount"] > delivered["gmv"]]
    print(f"\n  discount > gmv rows (DELIVERED):     {len(disc_gt):,}")
    if len(disc_gt) > 0:
        print("  Sample discount > gmv:")
        print(disc_gt[["order_id", "gmv", "discount", "promo_code", "delivery_fee", "created_at_ist"]].head(5).to_string(index=False))

    # Check low GMV
    print(f"  GMV < 50 rows (DELIVERED):           {int((delivered['gmv'] < 50).sum()):,}")
    print(f"  GMV == 1.00 rows (DELIVERED):        {int((delivered['gmv'] == 1.0).sum()):,}")
    print("  GMV quantiles:", delivered["gmv"].quantile([0, 0.001, 0.01, 0.05, 0.5, 0.95, 0.99, 1.0]).round(2).to_dict())

    # Check negative (gmv - discount)
    neg_net_goods = (delivered["gmv"] - delivered["discount"]) < 0
    print(f"  Rows with (gmv - discount) < 0:      {int(neg_net_goods.sum()):,}")

    # Check night orders at non-night-enabled stores
    delivered = delivered.merge(stores[["store_id", "city", "night_enabled"]].rename(columns={"city": "store_city"}), on="store_id", how="left")
    city_store_mismatch = int((delivered["city_clean"] != delivered["store_city"]).sum())
    non_night_store_night_ord = int((delivered["is_night_ist"] & (~delivered["night_enabled"])).sum())
    print(f"  City mismatch vs stores.csv:         {city_store_mismatch:,}")
    print(f"  Night orders at non-night stores:    {non_night_store_night_ord:,}")

    # Check delivery_fee by period and experiment group (since launch)
    delivered = delivered.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
    sl = delivered[delivered["since_launch"]]
    print("\n  delivery_fee x period x experiment_group (Since Launch, DELIVERED):")
    print(pd.crosstab([sl["period"], sl["experiment_group"]], sl["delivery_fee"], margins=True).to_string())

    # Check promo_code by period
    print("\n  promo_code x period (Since Launch, DELIVERED):")
    print(pd.crosstab(sl["period"], sl["promo_code"].fillna("NONE"), margins=True).to_string())

    # Check delivered_minutes vs promised_minutes
    delivered["on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]
    print("\n  promised_minutes x period (All 16 weeks, DELIVERED):")
    print(pd.crosstab(delivered["period"], delivered["promised_minutes"], margins=True).to_string())

    # Check UTC->IST shift on DEDUPED DELIVERED since launch!
    sl_utc = sl[sl["source_system"] == "legacy_pos"]
    sl_raw_hr = pd.to_datetime(
        sl_utc["created_at"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False),
        format="ISO8601",
    ).dt.hour
    sl_flipped_to_night = int((~sl_raw_hr.isin([0, 1, 2, 3]) & sl_utc["is_night_ist"]).sum())
    sl_flipped_to_day = int((sl_raw_hr.isin([0, 1, 2, 3]) & (~sl_utc["is_night_ist"])).sum())
    print(f"\n  Since-launch DELIVERED UTC orders flipping Day->Night after fix: {sl_flipped_to_night:,}")
    print(f"  Since-launch DELIVERED UTC orders flipping Night->Day after fix: {sl_flipped_to_day:,}")

    # Check store-nights count since launch
    launch_date = pd.Timestamp("2026-09-28")
    max_date = delivered["order_date"].max()
    n_nights = (max_date - launch_date).days + 1
    night_stores = stores[stores["night_enabled"]]
    total_store_nights = n_nights * len(night_stores)
    active_store_nights = delivered[delivered["since_launch"] & delivered["is_night_ist"]].groupby(["store_id", "order_date"]).ngroups
    zero_order_store_nights = total_store_nights - active_store_nights
    print(f"\n=== STORE-NIGHTS AUDIT (Since Launch) ===")
    print(f"  Launch date: {launch_date.date()}, Last order date: {max_date.date()}, Total nights: {n_nights}")
    print(f"  Night-enabled stores: {len(night_stores)} ({night_stores.groupby('city').size().to_dict()})")
    print(f"  Total possible store-nights: {total_store_nights:,}")
    print(f"  Store-nights WITH >=1 order: {active_store_nights:,}")
    print(f"  Store-nights WITH 0 orders:  {zero_order_store_nights:,}")
    print(f"  Total night store fixed cost: INR {total_store_nights * cost_sheet['night_store_cost_per_store_per_night_inr']:,.2f}")

    # Attach refund info to delivered orders for convenience
    ref_agg = (
        refunded.groupby("parent_order_id")["gmv"]
        .sum()
        .reset_index()
        .rename(columns={"parent_order_id": "order_id", "gmv": "refund_gmv_neg"})
    )
    delivered = delivered.merge(ref_agg, on="order_id", how="left")
    delivered["refund_gmv_neg"] = delivered["refund_gmv_neg"].fillna(0.0)
    delivered["refund_amount"] = -delivered["refund_gmv_neg"]
    delivered["is_refunded"] = delivered["refund_amount"] > 0

    # Attach rider cost by IST hour
    delivered = delivered.merge(
        rider_costs.rename(columns={"hour": "hour_ist"}),
        on="hour_ist",
        how="left",
    )

    # Hour band labeling
    def hour_band(h: int) -> str:
        if 0 <= h <= 3:
            return "00-03 (Night)"
        elif 4 <= h <= 5:
            return "04-05 (Early Morning)"
        elif 6 <= h <= 11:
            return "06-11 (Morning)"
        elif 12 <= h <= 17:
            return "12-17 (Afternoon)"
        elif 18 <= h <= 21:
            return "18-21 (Evening Peak)"
        else:
            return "22-23 (Late Evening)"

    delivered["hour_band"] = delivered["hour_ist"].apply(hour_band)

    # Keep clean schema for cleaned_orders.csv
    clean_cols = [
        "order_id", "customer_id", "store_id", "rider_id", "city_clean",
        "created_at_ist", "order_date", "week_num", "hour_ist", "hour_band",
        "period", "is_night_ist", "since_launch", "source_system", "status",
        "gmv", "discount", "delivery_fee", "promo_code",
        "promised_minutes", "delivered_minutes", "on_time",
        "refund_amount", "is_refunded", "night_enabled", "experiment_group",
        "rider_cost_per_order",
    ]
    delivered_out = delivered[clean_cols].rename(columns={"city_clean": "city", "is_night_ist": "is_night"})
    delivered_out.to_csv(OUT_DIR / "cleaned_delivered_orders.csv", index=False)

    # Also save cleaned refunded & cancelled
    refunded_out = refunded[["order_id", "parent_order_id", "customer_id", "store_id", "rider_id", "city_clean", "created_at_ist", "source_system", "status", "gmv"]].rename(columns={"city_clean": "city"})
    refunded_out.to_csv(OUT_DIR / "cleaned_refunded_orders.csv", index=False)

    cancelled_out = cancelled[["order_id", "customer_id", "store_id", "rider_id", "city_clean", "created_at_ist", "source_system", "status", "gmv", "discount", "delivery_fee", "promo_code", "promised_minutes"]].rename(columns={"city_clean": "city"})
    cancelled_out.to_csv(OUT_DIR / "cleaned_cancelled_orders.csv", index=False)

    refund_full_count = int(ref_join["is_full_refund"].sum())
    refund_partial_count = int((~ref_join["is_full_refund"]).sum())

    # Free large intermediate DataFrames before SQLite load
    import csv
    import gc
    del raw_orders, df, df_sorted, df_dedup, df_no_test_first, df_valid, dup_grp, ref_join, sl
    gc.collect()

    def csv_to_sqlite(csv_path: Path, table_name: str, conn: sqlite3.Connection, int_cols=None, float_cols=None):
        """Stream a CSV directly into SQLite with low memory usage."""
        int_cols = set(int_cols or [])
        float_cols = set(float_cols or [])
        with open(csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            headers = next(reader)
            col_defs = []
            for h in headers:
                if h in int_cols:
                    col_defs.append(f'"{h}" INTEGER')
                elif h in float_cols:
                    col_defs.append(f'"{h}" REAL')
                else:
                    col_defs.append(f'"{h}" TEXT')
            conn.execute(f'CREATE TABLE "{table_name}" ({", ".join(col_defs)})')
            placeholders = ", ".join(["?"] * len(headers))
            insert_sql = f'INSERT INTO "{table_name}" VALUES ({placeholders})'
            batch = []
            for row in reader:
                conv = []
                for h, val in zip(headers, row):
                    if val == "":
                        conv.append(None)
                    elif h in int_cols:
                        if val in ("True", "true"):
                            conv.append(1)
                        elif val in ("False", "false"):
                            conv.append(0)
                        else:
                            conv.append(int(float(val)))
                    elif h in float_cols:
                        conv.append(float(val))
                    else:
                        conv.append(val)
                batch.append(conv)
                if len(batch) >= 10000:
                    conn.executemany(insert_sql, batch)
                    batch.clear()
            if batch:
                conn.executemany(insert_sql, batch)

    # Save cleaned SQLite DB for independent SQL validation (low-memory streaming load)
    db_path = OUT_DIR / "zippto.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)

    csv_to_sqlite(
        DATA_DIR / "orders.csv", "raw_orders", conn,
        int_cols=["promised_minutes", "is_test"],
        float_cols=["gmv", "discount", "delivery_fee", "delivered_minutes"],
    )
    csv_to_sqlite(
        OUT_DIR / "cleaned_delivered_orders.csv", "clean_orders", conn,
        int_cols=["week_num", "hour_ist", "is_night", "since_launch", "promised_minutes", "on_time", "is_refunded", "night_enabled"],
        float_cols=["gmv", "discount", "delivery_fee", "delivered_minutes", "refund_amount", "rider_cost_per_order"],
    )
    csv_to_sqlite(
        OUT_DIR / "cleaned_refunded_orders.csv", "clean_refunds", conn,
        float_cols=["gmv"],
    )
    csv_to_sqlite(
        OUT_DIR / "cleaned_cancelled_orders.csv", "clean_cancelled", conn,
        int_cols=["promised_minutes"],
        float_cols=["gmv", "discount", "delivery_fee"],
    )
    csv_to_sqlite(DATA_DIR / "customers.csv", "customers", conn)
    csv_to_sqlite(DATA_DIR / "stores.csv", "stores", conn, int_cols=["night_enabled"])
    csv_to_sqlite(DATA_DIR / "riders.csv", "riders", conn)
    csv_to_sqlite(DATA_DIR / "experiment_assignment.csv", "experiment_assignment", conn)
    csv_to_sqlite(
        DATA_DIR / "cost_rider_by_hour.csv", "cost_rider_by_hour", conn,
        int_cols=["hour"], float_cols=["rider_cost_per_order"],
    )

    # Create useful indexes
    conn.execute("CREATE INDEX idx_clean_order_id ON clean_orders(order_id)")
    conn.execute("CREATE INDEX idx_clean_cust ON clean_orders(customer_id)")
    conn.execute("CREATE INDEX idx_clean_city ON clean_orders(city)")
    conn.execute("CREATE INDEX idx_clean_date ON clean_orders(order_date)")
    conn.execute("CREATE INDEX idx_ref_parent ON clean_refunds(parent_order_id)")
    conn.commit()
    conn.close()

    # Save structured M1 audit JSON
    m1_audit = {
        "raw_rows": n_raw,
        "raw_utc_rows": n_raw_utc,
        "raw_ist_rows": n_raw - n_raw_utc,
        "raw_test_rows": n_raw_test,
        "raw_exact_full_row_dups": n_raw_exact_dups,
        "raw_duplicate_order_ids": n_raw_order_id_dups,
        "duplicates_removed_by_status": dup_by_status,
        "duplicates_removed_by_is_test": {str(k): int(v) for k, v in dup_by_test.items()},
        "duplicates_removed_if_test_dropped_first": n_dups_if_test_first,
        "test_removed_after_dedup": n_test_removed_after_dedup,
        "status_counts_after_dedup_no_test": status_counts_after,
        "clean_delivered_all_16w": int(len(delivered_out)),
        "clean_refunded_unique": int(len(refunded_out)),
        "clean_cancelled_unique": int(len(cancelled_out)),
        "city_dirty_raw_rows": n_city_dirty_raw,
        "city_mapping_counts": city_mapping_counts.to_dict(orient="records"),
        "utc_raw_flipped_to_night": utc_flipped_to_night,
        "utc_raw_flipped_to_day": utc_flipped_to_day,
        "utc_since_launch_delivered_flipped_to_night": sl_flipped_to_night,
        "utc_since_launch_delivered_flipped_to_day": sl_flipped_to_day,
        "dup_ts_diff_after_fix": ts_diff_after_fix,
        "dup_city_diff_after_fix": city_diff_after_fix,
        "dup_other_field_diffs": other_diffs,
        "refund_matched": n_ref_matched,
        "refund_unmatched": n_ref_unmatched,
        "refund_full_count": refund_full_count,
        "refund_partial_count": refund_partial_count,
        "discount_gt_gmv_delivered": int(len(disc_gt)),
        "gmv_eq_1_delivered": int((delivered["gmv"] == 1.0).sum()),
        "gmv_lt_50_delivered": int((delivered["gmv"] < 50).sum()),
        "store_nights_total": total_store_nights,
        "store_nights_active": active_store_nights,
        "store_nights_zero_orders": zero_order_store_nights,
        "total_nights_since_launch": n_nights,
        "launch_date": str(launch_date.date()),
        "last_order_date": str(max_date.date()),
    }
    with open(OUT_DIR / "m1_audit.json", "w", encoding="utf-8") as f:
        json.dump(m1_audit, f, indent=2)

    print("\nSaved:")
    print("  outputs/cleaned_delivered_orders.csv")
    print("  outputs/cleaned_refunded_orders.csv")
    print("  outputs/cleaned_cancelled_orders.csv")
    print("  outputs/zippto.db")
    print("  outputs/m1_audit.json")


if __name__ == "__main__":
    main()
