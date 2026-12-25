"""
Step 1: Full Dataset Inspection & Environment Check for Zippto Night Owl
Inspects all CSV and JSON files in data/ without modifying any raw data.
"""

from pathlib import Path
import json
import sys

# Check available libraries first
print("=== PYTHON ENVIRONMENT ===")
print(f"Python: {sys.version}")
for pkg in [
    "pandas",
    "numpy",
    "scipy",
    "statsmodels",
    "sklearn",
    "matplotlib",
    "seaborn",
    "plotly",
    "duckdb",
    "sqlite3",
    "reportlab",
    "fpdf",
    "streamlit",
    "openpyxl",
]:
    try:
        mod = __import__(pkg)
        ver = getattr(mod, "__version__", "built-in/ok")
        print(f"  {pkg:14s}: OK ({ver})")
    except ImportError:
        print(f"  {pkg:14s}: MISSING")

import pandas as pd
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
OUT_DIR = PROJECT_DIR / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

summary = {}

print("\n=== SMALL CONFIG / REFERENCE FILES ===")
with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)
print("cost_sheet.json:", json.dumps(cost_sheet, indent=2))
summary["cost_sheet"] = cost_sheet

rider_costs = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")
print("\ncost_rider_by_hour.csv shape:", rider_costs.shape)
print(rider_costs.groupby("rider_cost_per_order")["hour"].apply(list))

csv_files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
]

dfs = {}
for fname in csv_files:
    path = DATA_DIR / fname
    df = pd.read_csv(path, low_memory=False)
    dfs[fname] = df
    print(f"\n=== {fname} ===")
    print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print("Columns & dtypes:")
    for col in df.columns:
        nulls = int(df[col].isna().sum())
        nuniq = int(df[col].nunique(dropna=True))
        print(f"  {col:20s} dtype={str(df[col].dtype):10s} nulls={nulls:8,} unique={nuniq:8,}")
    exact_dups = int(df.duplicated().sum())
    print(f"Exact duplicate rows: {exact_dups:,}")
    print("Sample (first 3 rows):")
    print(df.head(3).to_string(index=False))

    summary[fname] = {
        "rows": int(df.shape[0]),
        "cols": int(df.shape[1]),
        "columns": list(df.columns),
        "nulls": {c: int(df[c].isna().sum()) for c in df.columns},
        "unique": {c: int(df[c].nunique(dropna=True)) for c in df.columns},
        "exact_dups": exact_dups,
    }

print("\n=== DEEP AUDIT: orders.csv ===")
orders = dfs["orders.csv"]

print("\n1. Status value counts:")
print(orders["status"].value_counts(dropna=False).to_string())

print("\n2. is_test value counts:")
print(orders["is_test"].value_counts(dropna=False).to_string())

print("\n3. source_system value counts:")
print(orders["source_system"].value_counts(dropna=False).to_string())

print("\n4. city value counts (raw, showing repr to catch trailing spaces):")
for city_val, cnt in orders["city"].value_counts(dropna=False).items():
    print(f"  {repr(city_val):20s}: {cnt:,}")

print("\n5. promo_code value counts:")
print(orders["promo_code"].value_counts(dropna=False).to_string())

print("\n6. Duplicate checks on orders.csv:")
print(f"  Exact full-row duplicates: {orders.duplicated().sum():,}")
print(f"  Duplicate (order_id, status): {orders.duplicated(subset=['order_id', 'status']).sum():,}")
print(f"  Duplicate order_id (all statuses): {orders.duplicated(subset=['order_id']).sum():,}")
print(f"  Duplicate order_id where status == DELIVERED: {orders[orders['status']=='DELIVERED'].duplicated(subset=['order_id']).sum():,}")

# Check order_id multiplicity by status combination
ord_statuses = orders.groupby("order_id")["status"].apply(lambda s: "+".join(sorted(s.unique()))).value_counts()
print("  order_id status combinations:")
print(ord_statuses.to_string())

print("\n7. Negative / zero numeric checks:")
for col in ["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]:
    s = orders[col]
    print(f"  {col:20s}: min={s.min()}, p50={s.median()}, max={s.max()}, neg={(s<0).sum():,}, zero={(s==0).sum():,}, null={s.isna().sum():,}")

print("\n  Check GMV sign by status:")
print(orders.groupby("status")["gmv"].agg(["count", "min", "median", "max", lambda x: (x < 0).sum()]).rename(columns={"<lambda_0>": "neg_count"}).to_string())

print("\n  Check discount > gmv (for positive GMV):")
pos_gmv = orders[orders["gmv"] > 0]
print(f"  Rows with discount > gmv: {(pos_gmv['discount'] > pos_gmv['gmv']).sum():,}")
print(f"  Rows with discount < 0: {(orders['discount'] < 0).sum():,}")

print("\n  Check delivery_fee by status:")
print(orders.groupby("status")["delivery_fee"].value_counts(dropna=False).to_string())

print("\n  Check promised_minutes value counts:")
print(orders["promised_minutes"].value_counts(dropna=False).sort_index().to_string())

print("\n  Check delivered_minutes anomalies by status:")
print(orders.groupby("status")["delivered_minutes"].agg(["count", "min", "median", "max", lambda x: x.isna().sum()]).rename(columns={"<lambda_0>": "null_count"}).to_string())

print("\n8. Timestamp format & timezone audit:")
has_z = orders["created_at"].astype(str).str.endswith("Z")
has_t = orders["created_at"].astype(str).str.contains("T", na=False)
has_plus = orders["created_at"].astype(str).str.contains(r"\+", na=False)
print("  Cross-tab source_system vs ends with 'Z':")
print(pd.crosstab(orders["source_system"].fillna("NULL"), has_z, margins=True).to_string())
print("  Cross-tab source_system vs contains 'T':")
print(pd.crosstab(orders["source_system"].fillna("NULL"), has_t, margins=True).to_string())
print("  Contains '+' timezone offset:", int(has_plus.sum()))
print("  Sample created_at by source_system:")
for ss in orders["source_system"].dropna().unique():
    print(f"    {ss}: {orders.loc[orders['source_system']==ss, 'created_at'].head(3).tolist()}")

# Check if exact duplicates have different source_system or timestamps
deliv = orders[orders["status"] == "DELIVERED"]
dup_ids = deliv[deliv.duplicated(subset=["order_id"], keep=False)]["order_id"]
print(f"\n  Number of DELIVERED order_ids with >1 DELIVERED row: {dup_ids.nunique():,}")
if dup_ids.nunique() > 0:
    sample_dup = deliv[deliv["order_id"].isin(dup_ids.unique()[:3])].sort_values("order_id")
    print("  Sample duplicate DELIVERED rows:")
    print(sample_dup.to_string(index=False))

    # Check if duplicate DELIVERED rows are identical across all columns
    exact_vs_key = deliv.duplicated().sum()
    key_dups = deliv.duplicated(subset=["order_id"]).sum()
    print(f"  DELIVERED exact full-row dups: {exact_vs_key:,} vs order_id dups: {key_dups:,}")
    if exact_vs_key != key_dups:
        # Inspect differing columns among duplicate order_ids
        grp = deliv[deliv["order_id"].isin(dup_ids)]
        diff_counts = {}
        for c in deliv.columns:
            if c == "order_id":
                continue
            n_diff = (grp.groupby("order_id")[c].nunique(dropna=False) > 1).sum()
            if n_diff > 0:
                diff_counts[c] = int(n_diff)
        print("  Columns differing across duplicate DELIVERED order_ids:", diff_counts)

print("\n9. Check REFUNDED rows relationship to DELIVERED rows:")
refunds = orders[orders["status"] == "REFUNDED"]
deliv_ids = set(deliv["order_id"])
print(f"  Total REFUNDED rows: {len(refunds):,}")
print(f"  Unique REFUNDED order_ids: {refunds['order_id'].nunique():,}")
print(f"  Duplicate REFUNDED order_ids: {refunds.duplicated(subset=['order_id']).sum():,}")
print(f"  Exact duplicate REFUNDED rows: {refunds.duplicated().sum():,}")
print(f"  REFUNDED order_ids present in DELIVERED: {refunds['order_id'].isin(deliv_ids).sum():,}")
print(f"  REFUNDED order_ids NOT in DELIVERED: {(~refunds['order_id'].isin(deliv_ids)).sum():,}")
print(f"  REFUNDED with is_test==True: {(refunds['is_test']==True).sum():,}")
sample_ref_ids = refunds["order_id"].head(2).tolist()
print("  Sample order_id with REFUNDED row:")
print(orders[orders["order_id"].isin(sample_ref_ids)].sort_values(["order_id", "status"]).to_string(index=False))

print("\n10. Check CANCELLED rows:")
cancelled = orders[orders["status"] == "CANCELLED"]
print(f"  Total CANCELLED rows: {len(cancelled):,}")
print(f"  CANCELLED unique order_ids: {cancelled['order_id'].nunique():,}")
print(f"  CANCELLED order_ids also in DELIVERED: {cancelled['order_id'].isin(deliv_ids).sum():,}")
print(f"  CANCELLED with is_test==True: {(cancelled['is_test']==True).sum():,}")

print("\n11. Check Test Orders:")
test_rows = orders[orders["is_test"] == True]
print(f"  is_test==True rows: {len(test_rows):,}")
print(test_rows["status"].value_counts(dropna=False).to_string())
print(f"  Test order customer_ids sample: {test_rows['customer_id'].unique()[:10].tolist()}")
cust_ids = set(dfs["customers.csv"]["customer_id"])
print(f"  Test rows whose customer_id is NOT in customers.csv: {(~test_rows['customer_id'].isin(cust_ids)).sum():,}")
print(f"  Non-test rows whose customer_id is NOT in customers.csv: {(~orders[orders['is_test']!=True]['customer_id'].isin(cust_ids)).sum():,}")

print("\n12. Check for hidden test orders (e.g., TEST prefix, suspicious customer/store/rider IDs):")
print("  order_id prefixes:", orders["order_id"].astype(str).str[:1].value_counts().to_dict())
print("  customer_id NOT in customers.csv total:", int((~orders["customer_id"].isin(cust_ids)).sum()))
store_ids = set(dfs["stores.csv"]["store_id"])
rider_ids = set(dfs["riders.csv"]["rider_id"])
exp_ids = set(dfs["experiment_assignment.csv"]["customer_id"])
print("  store_id NOT in stores.csv total:", int((~orders["store_id"].isin(store_ids)).sum()))
print("  rider_id NOT in riders.csv total:", int((~orders["rider_id"].isin(rider_ids)).sum()))
print("  non-test orders customer_id NOT in experiment_assignment.csv:", int((~orders[orders["is_test"]!=True]["customer_id"].isin(exp_ids)).sum()))

print("\n=== DEEP AUDIT: Dimension Tables ===")
cust = dfs["customers.csv"]
exp = dfs["experiment_assignment.csv"]
stores = dfs["stores.csv"]
riders = dfs["riders.csv"]

print("customers.csv city counts:", cust["city"].value_counts(dropna=False).to_dict())
print("customers.csv signup_date min/max:", cust["signup_date"].min(), "to", cust["signup_date"].max())
print("customers.csv duplicate customer_id:", int(cust.duplicated(subset=["customer_id"]).sum()))

print("\nexperiment_assignment.csv group counts:")
print(exp["experiment_group"].value_counts(dropna=False).to_string())
print("experiment_assignment.csv assigned_at counts:")
print(exp["assigned_at"].value_counts(dropna=False).to_string())
print("experiment_assignment.csv duplicate customer_id:", int(exp.duplicated(subset=["customer_id"]).sum()))
print("customers in customers.csv but not experiment:", len(cust_ids - exp_ids))
print("customers in experiment but not customers.csv:", len(exp_ids - cust_ids))

print("\nstores.csv:")
print(stores.to_string(index=False))

print("\nriders.csv city counts:", riders["city"].value_counts(dropna=False).to_dict())

# Cross-check city consistency between orders (stripped/title), stores, customers, riders
ord_clean_city = orders[orders["is_test"] != True].copy()
ord_clean_city["city_norm"] = ord_clean_city["city"].astype(str).str.strip().str.title()
ord_m = ord_clean_city.merge(stores[["store_id", "city"]], on="store_id", suffixes=("", "_store"), how="left")
mismatch_store = (ord_m["city_norm"] != ord_m["city_store"]).sum()
print(f"\nCity mismatch between normalized order city and store city (non-test): {mismatch_store:,}")
if mismatch_store > 0:
    print(ord_m[ord_m["city_norm"] != ord_m["city_store"]][["order_id", "city", "city_norm", "store_id", "city_store"]].head(5).to_string(index=False))

ord_c = ord_clean_city.merge(cust[["customer_id", "city"]], on="customer_id", suffixes=("", "_cust"), how="left")
mismatch_cust = (ord_c["city_norm"] != ord_c["city_cust"]).sum()
print(f"City mismatch between normalized order city and customer city (non-test): {mismatch_cust:,}")

with open(OUT_DIR / "step1_inspection_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print("\nSaved summary to outputs/step1_inspection_summary.json")
