# Power BI Build Guide — Zippto Night Owl Dashboard

If you also want to recreate the interactive dashboard in **Power BI Desktop**, load the cleaned CSVs from `outputs/` and follow this star schema:

## 1. Data Model (Star Schema)
- **Fact table:** `cleaned_delivered_orders.csv` (316,981 rows)
- **Dimensions:**
  - `stores.csv` → link `store_id` (1 → Many)
  - `customers.csv` → link `customer_id` (1 → Many)
  - `experiment_assignment.csv` → link `customer_id` (1 → Many)
  - `cost_rider_by_hour.csv` → link `hour_ist` = `hour` (1 → Many)
  - `Calendar` table (DAX): `CALENDAR(DATE(2026,8,3), DATE(2026,11,22))` → link `order_date`

## 2. Key DAX Measures
```dax
Orders = COUNTROWS(cleaned_delivered_orders)

Gross GMV = SUM(cleaned_delivered_orders[gmv])

Net GMV = SUMX(cleaned_delivered_orders, cleaned_delivered_orders[gmv] - cleaned_delivered_orders[refund_amount])

AOV = DIVIDE([Gross GMV], [Orders])

On-Time % = DIVIDE(CALCULATE([Orders], cleaned_delivered_orders[on_time] = TRUE()), [Orders])

Net Revenue =
SUMX(
    cleaned_delivered_orders,
    0.22 * (cleaned_delivered_orders[gmv] - cleaned_delivered_orders[discount])
    + cleaned_delivered_orders[delivery_fee]
)

Variable CM =
[Net Revenue]
- SUM(cleaned_delivered_orders[rider_cost_per_order])
- ([Orders] * 7)

Night Store Fixed Cost =
VAR NightStores = CALCULATE(COUNTROWS(stores), stores[night_enabled] = TRUE())
VAR NightsInScope =
    COUNTROWS(
        FILTER(VALUES('Calendar'[Date]), 'Calendar'[Date] >= DATE(2026,9,28))
    )
RETURN
IF(
    SELECTEDVALUE(cleaned_delivered_orders[period], "Night") = "Day",
    0,
    NightStores * NightsInScope * 2300
)

Contribution Margin = [Variable CM] - [Night Store Fixed Cost]

CM per Order = DIVIDE([Contribution Margin], [Orders])

Night Repeat Rate % =
VAR CustTable =
    SUMMARIZE(
        FILTER(cleaned_delivered_orders, cleaned_delivered_orders[is_night] = TRUE() && cleaned_delivered_orders[since_launch] = TRUE()),
        cleaned_delivered_orders[customer_id],
        "OrdCnt", COUNTROWS(cleaned_delivered_orders)
    )
RETURN
DIVIDE(COUNTROWS(FILTER(CustTable, [OrdCnt] >= 2)), COUNTROWS(CustTable))
```

## 3. Slicers & Drill-Through
- Add slicers for `stores[city]`, `cleaned_delivered_orders[hour_band]`, `cleaned_delivered_orders[week_num]`, and `experiment_assignment[experiment_group]`.
- Create a **Matrix visual** with hierarchy `city` → `store_id` for drill-down.
