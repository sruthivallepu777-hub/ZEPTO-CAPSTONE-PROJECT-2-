import os
import numpy as np
import pandas as pd

rng = np.random.default_rng(2608)
os.makedirs("data", exist_ok=True)

# 1) SKU master: 30 core SKUs + 3 launched on 2025-09-08
cats = {
    "Sweets": ((250, 900), (15, 45), [
        "Kaju Katli 250g", "Soan Papdi 500g", "Gulab Jamun Tin 1kg",
        "Motichoor Ladoo 500g", "Rasgulla Tin 1kg", "Dark Chocolate Gift Box",
        "Sugar-Free Mithai Box",
    ]),
    "Dry Fruits": ((300, 1100), (10, 30), [
        "Almonds 500g", "Cashews 500g", "Raisins 500g",
        "Pistachios 250g", "Mixed Dry Fruit Box 1kg",
    ]),
    "Diyas & Decor": ((60, 600), (8, 25), [
        "Clay Diya Pack of 12", "Rangoli Colour Set", "LED String Lights 10m",
        "Puja Thali Set", "Torana Door Hanging", "Eco Clay Diya Set",
    ]),
    "Snacks": ((60, 250), (30, 90), [
        "Namkeen Mix 400g", "Banana Chips 200g", "Chakli 250g",
        "Roasted Makhana 100g", "Masala Peanuts 200g",
    ]),
    "Beverages": ((60, 450), (30, 90), [
        "Masala Chai 500g", "Filter Coffee 250g", "Mango Juice 1L",
        "Coconut Water 200ml", "Rose Sharbat 750ml",
    ]),
    "Staples": ((60, 900), (40, 100), [
        "Sunflower Oil 1L", "Atta 5kg", "Toor Dal 1kg",
        "Sugar 1kg", "Ghee 500ml",
    ]),
}

rows = []
for cat, (pr, ur, names) in cats.items():
    for nm in names:
        rows.append([
            cat,
            nm,
            int(rng.integers(pr[0] // 5, pr[1] // 5 + 1)) * 5,
            int(rng.integers(*ur)),
        ])

sku = pd.DataFrame(rows, columns=["category", "sku_name", "price_inr", "base_units"])
cold_names = ["Dark Chocolate Gift Box", "Sugar-Free Mithai Box", "Eco Clay Diya Set"]
sku = pd.concat([
    sku[~sku.sku_name.isin(cold_names)],
    sku[sku.sku_name.isin(cold_names)],
], ignore_index=True)
sku.insert(0, "sku_id", [f"SKU{i + 1:03d}" for i in range(len(sku))])
sku["launch_date"] = np.where(sku.index >= 30, "2025-09-08", "2023-01-02")
sku[["sku_id", "sku_name", "category", "launch_date"]].to_csv("data/sku_master.csv", index=False)

# 2) Calendar: Monday-start weeks and festive-week labels
days = pd.date_range("2023-01-02", "2025-11-02")
fest = {
    "Holi": ["2023-03-06", "2024-03-25", "2025-03-10"],
    "Raksha Bandhan": ["2023-08-28", "2024-08-19", "2025-08-04"],
    "Ganesh Chaturthi": ["2023-09-18", "2024-09-02", "2025-08-25"],
    "Navratri": [
        "2023-10-16", "2023-10-23", "2024-09-30",
        "2024-10-07", "2025-09-22", "2025-09-29",
    ],
    "Diwali run-up": ["2023-10-30", "2024-10-21", "2025-10-13"],
    "Diwali": ["2023-11-06", "2024-10-28", "2025-10-20"],
    "Post-Diwali": ["2023-11-13", "2024-11-04", "2025-10-27"],
}
label = {d: k for k, v in fest.items() for d in v}
cal = pd.DataFrame({"date": days})
cal["week_start"] = cal.date - pd.to_timedelta(cal.date.dt.day_of_week, unit="D")
cal["week_no"] = (cal.week_start - pd.Timestamp("2023-01-02")).dt.days // 7 + 1
cal["festival_label"] = cal.week_start.dt.strftime("%Y-%m-%d").map(label).fillna("")
cal["is_festive_week"] = (cal.festival_label != "").astype(int)
cal.assign(
    date=cal.date.dt.strftime("%Y-%m-%d"),
    week_start=cal.week_start.dt.strftime("%Y-%m-%d"),
).to_csv("data/calendar.csv", index=False)

# 3) Daily demand
order = list(cats)
mult = {
    "Holi": [1.6, 1.05, 1.0, 1.5, 1.6, 1.0],
    "Raksha Bandhan": [2.0, 1.5, 1.0, 1.2, 1.0, 1.0],
    "Ganesh Chaturthi": [1.7, 1.2, 1.4, 1.1, 1.0, 1.0],
    "Navratri": [1.3, 1.4, 1.1, 1.2, 1.0, 1.25],
    "Diwali run-up": [1.8, 1.7, 2.2, 1.3, 1.1, 1.1],
    "Diwali": [2.6, 2.3, 3.2, 1.6, 1.3, 1.2],
    "Post-Diwali": [0.8, 0.85, 0.7, 0.95, 1.0, 1.0],
}
wk = np.array([0.9, 0.9, 0.95, 1.0, 1.1, 1.25, 1.2])
recs = []
for _, s in sku.iterrows():
    start = pd.Timestamp(s.launch_date)
    sjit = rng.normal(1, 0.08)
    for _, g in cal.groupby("week_no"):
        if g.date.iloc[0] < start or g.date.iloc[0] > pd.Timestamp("2025-10-05"):
            continue
        lab = g.festival_label.iloc[0]
        m = mult[lab][order.index(s.category)] * sjit if lab else 1.0
        m *= rng.normal(1, 0.06) if lab else 1.0
        shock = rng.normal(1, 0.07)
        for d in g.date:
            mu = (
                s.base_units
                * wk[d.day_of_week]
                * (1 + 0.35 * (d - pd.Timestamp("2023-01-02")).days / 365)
                * m
                * shock
            )
            recs.append((
                d.strftime("%Y-%m-%d"),
                s.sku_id,
                max(0, int(round(mu * rng.lognormal(0, 0.12)))),
                s.price_inr,
            ))

raw = pd.DataFrame(recs, columns=["sale_date", "sku_id", "units_sold", "selling_price"])

# 4) Inject mess
raw["units_sold"] = raw.units_sold.astype(float)
n = len(raw)
raw.loc[rng.choice(n, 12, replace=False), "units_sold"] = rng.integers(2000, 9000, 12)
raw.loc[rng.choice(n, int(n * 0.008), replace=False), "units_sold"] = np.nan
pick = rng.random(n)
raw["selling_price"] = [
    ("Rs. " if p < 0.2 else "₹" if p < 0.8 else "") + str(v)
    for p, v in zip(pick, raw.selling_price)
]
pick = rng.random(n)
raw["sku_id"] = [
    v.lower() if p < 0.04 else v + " " if p < 0.07 else v
    for p, v in zip(pick, raw.sku_id)
]
raw = pd.concat([raw, raw.sample(50, random_state=1)], ignore_index=True)
raw.to_csv("data/raw_daily_sales.csv", index=False)
print(len(raw), "raw rows written")
