from __future__ import annotations
import os
import numpy as np
import pandas as pd
import forecast

ORIGINS = [94, 113, 134]
OUT_PATH = "outputs/backtest.csv"

def _safe_ape(actual: float, pred: float) -> float:
    if pd.isna(actual) or actual == 0 or pd.isna(pred):
        return np.nan
    return float(abs(actual - pred) / actual * 100.0)

def run_backtest(origins=None, weekly=None, sku_master=None, calendar=None) -> pd.DataFrame:
    origins = ORIGINS if origins is None else origins
    weekly = pd.read_csv("data/weekly_demand.csv") if weekly is None else weekly
    sku_master = pd.read_csv("data/sku_master.csv") if sku_master is None else sku_master
    calendar = pd.read_csv("data/calendar.csv") if calendar is None else calendar
    frames = []
    for origin in origins:
        fc = forecast.make_forecast(origin, weekly=weekly, sku_master=sku_master, calendar=calendar).copy()
        fc["origin"] = int(origin)
        fc["no_uplift_units"] = fc["baseline_units"]
        frames.append(fc)
    bt = pd.concat(frames, ignore_index=True)
    actuals = weekly[["sku_id", "week_no", "weekly_units"]].rename(columns={"weekly_units": "actual_units"})
    bt = bt.merge(actuals, on=["sku_id", "week_no"], how="left")
    bt["ape_uplift"] = [_safe_ape(a, f) for a, f in zip(bt["actual_units"], bt["forecast_units"])]
    bt["ape_no_uplift"] = [_safe_ape(a, b) for a, b in zip(bt["actual_units"], bt["no_uplift_units"])]
    cols = [
        "origin", "sku_id", "week_no", "week_start", "festival_label",
        "baseline_units", "no_uplift_units", "multiplier", "forecast_units",
        "actual_units", "price_inr", "value_inr", "ape_uplift", "ape_no_uplift",
    ]
    return bt[cols].sort_values(["origin", "week_no", "sku_id"]).reset_index(drop=True)

def main() -> None:
    os.makedirs("outputs", exist_ok=True)
    bt = run_backtest()
    bt.to_csv(OUT_PATH, index=False)
    print(f"Saved {OUT_PATH}: rows={len(bt)}")

if __name__ == "__main__":
    main()
