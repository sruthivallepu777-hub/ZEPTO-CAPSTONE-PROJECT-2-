import os
import pandas as pd

os.makedirs("data", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

df = pd.read_csv("data/raw_daily_sales.csv")

def report(step):
    distinct_skus = df["sku_id"].astype(str).str.strip().str.upper().nunique()
    print(f"{step}: rows={len(df)}, distinct_sku_id={distinct_skus}")

report("before_all")
df = df.drop_duplicates().copy()
report("after_rule_1_dedup")

df["sku_id"] = df["sku_id"].astype(str).str.strip().str.upper()
report("after_rule_2_sku_id")

df["price_inr"] = (
    df["selling_price"]
    .astype(str)
    .str.replace(r"[^0-9]", "", regex=True)
    .astype(int)
)
report("after_rule_3_price_inr")

df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce")
spikes = df[df["units_sold"] > 1000].copy()
spikes.to_csv("outputs/quarantine_spikes.csv", index=False)
df.loc[df["units_sold"] > 1000, "units_sold"] = pd.NA
report("after_rule_4_cap_spikes")
report("after_rule_5_keep_blanks")
print(f"blank_units_sold={int(df['units_sold'].isna().sum())}")

df["sale_date"] = pd.to_datetime(df["sale_date"]).dt.strftime("%Y-%m-%d")
df[["sale_date", "sku_id", "units_sold", "price_inr"]].to_csv(
    "data/clean_daily_sales.csv", index=False
)
print("Wrote data/clean_daily_sales.csv")
