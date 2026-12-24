from __future__ import annotations
import os
import pandas as pd

MIN_NON_FESTIVE_WEEKS = 4
HORIZON_LEN = 4
FORECAST_COLUMNS = [
    "sku_id", "week_no", "week_start", "festival_label",
    "baseline_units", "multiplier", "forecast_units", "price_inr", "value_inr",
]

def _load_inputs(weekly=None, sku_master=None, calendar=None):
    weekly = pd.read_csv("data/weekly_demand.csv") if weekly is None else weekly.copy()
    sku_master = pd.read_csv("data/sku_master.csv") if sku_master is None else sku_master.copy()
    calendar = pd.read_csv("data/calendar.csv") if calendar is None else calendar.copy()
    weekly["festival_label"] = weekly["festival_label"].fillna("")
    calendar["festival_label"] = calendar["festival_label"].fillna("")
    return weekly, sku_master, calendar

def baseline(weekly: pd.DataFrame, origin: int) -> pd.DataFrame:
    hist = weekly[
        (weekly["week_no"] <= origin)
        & (weekly["week_no"] >= origin - 11)
        & (weekly["is_festive_week"] == 0)
    ]
    grouped = hist.groupby("sku_id", as_index=False).agg(
        non_festive_weeks=("week_no", "nunique"),
        baseline_units=("weekly_units", "mean"),
    )
    return grouped[grouped["non_festive_weeks"] >= MIN_NON_FESTIVE_WEEKS].copy()

def festive_multipliers(origin: int, weekly=None, sku_master=None) -> pd.DataFrame:
    weekly, sku_master, _ = _load_inputs(weekly=weekly, sku_master=sku_master)
    hist = weekly[weekly["week_no"] <= origin].merge(sku_master[["sku_id", "category"]], on="sku_id", how="left")
    non_fest = hist[hist["is_festive_week"] == 0]
    fest = hist[(hist["is_festive_week"] == 1) & (hist["festival_label"] != "") & (hist["weekly_units"].notna())]
    ratios = []
    for row in fest.itertuples(index=False):
        w = int(row.week_no)
        prior = non_fest[(non_fest["sku_id"] == row.sku_id) & (non_fest["week_no"] >= w - 12) & (non_fest["week_no"] <= w - 1)]
        if prior["week_no"].nunique() >= MIN_NON_FESTIVE_WEEKS:
            prior_mean = prior["weekly_units"].mean()
            if pd.notna(prior_mean) and prior_mean > 0:
                ratios.append({"category": row.category, "festival_label": row.festival_label, "ratio": float(row.weekly_units) / float(prior_mean)})
    if not ratios:
        return pd.DataFrame(columns=["category", "festival_label", "multiplier", "n_obs"])
    rdf = pd.DataFrame(ratios)
    return rdf.groupby(["category", "festival_label"], as_index=False).agg(multiplier=("ratio", "mean"), n_obs=("ratio", "count"))

def make_forecast(origin: int, weekly=None, sku_master=None, calendar=None) -> pd.DataFrame:
    weekly, sku_master, calendar = _load_inputs(weekly=weekly, sku_master=sku_master, calendar=calendar)
    hist = weekly[weekly["week_no"] <= origin].copy()
    base_df = baseline(hist, origin)
    sku_info = (
        hist.sort_values("week_no").groupby("sku_id", as_index=False).agg(price_inr=("price_inr", "last"))
        .merge(sku_master[["sku_id", "category"]], on="sku_id", how="left")
    )
    qualifying = sku_info.merge(base_df[["sku_id", "baseline_units"]], on="sku_id", how="inner")
    mults = festive_multipliers(origin, weekly=hist, sku_master=sku_master)
    horizon_weeks = list(range(origin + 1, origin + HORIZON_LEN + 1))
    cal_horizon = (
        calendar[calendar["week_no"].isin(horizon_weeks)][["week_no", "week_start", "is_festive_week", "festival_label"]]
        .drop_duplicates(subset=["week_no"]).sort_values("week_no")
    )
    rows = []
    for h in cal_horizon.itertuples(index=False):
        for s in qualifying.itertuples(index=False):
            mult = 1.0
            if int(h.is_festive_week) == 1 and h.festival_label != "":
                match = mults[(mults["category"] == s.category) & (mults["festival_label"] == h.festival_label)]
                if not match.empty:
                    mult = float(match["multiplier"].iloc[0])
            f_units = float(s.baseline_units) * mult
            price = int(round(float(s.price_inr)))
            rows.append({
                "sku_id": s.sku_id, "week_no": int(h.week_no), "week_start": h.week_start,
                "festival_label": h.festival_label, "baseline_units": round(float(s.baseline_units), 4),
                "multiplier": round(mult, 4), "forecast_units": round(f_units, 4),
                "price_inr": price, "value_inr": round(f_units * price, 2),
            })
    return pd.DataFrame(rows, columns=FORECAST_COLUMNS).sort_values(["week_no", "value_inr", "sku_id"], ascending=[True, False, True]).reset_index(drop=True)

def main() -> None:
    os.makedirs("outputs", exist_ok=True)
    fc = make_forecast(144)
    fc.to_csv("outputs/forecast_145_148.csv", index=False)
    fc.to_csv("outputs/forecast_next4w.csv", index=False)
    print(f"Wrote outputs/forecast_145_148.csv and outputs/forecast_next4w.csv ({len(fc)} rows)")

if __name__ == "__main__":
    main()
