"""Build study tables from the daily location files."""

import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from defines import (
    ANNUAL_CSV,
    DAILY_DIR,
    MASTER_DAILY_CSV,
    MONTHLY_CSV,
    LAPSE_RATE_C_PER_KM,
    NASA_POWER_PARAMS,
    PERIOD_SUMMARY_CSV,
    PRECIP_SUM_PARAMS,
    SNOW_COVER_DAY_CM,
    SNOW_MELT_TMAX_C,
    SUMMER_MONTHS,
    WINTER_MONTHS,
    legacy_master_path,
)


def load_master():
    """Combine the daily files into one table."""
    frames = []
    for path in sorted(glob.glob(os.path.join(DAILY_DIR, "*.csv"))):
        frames.append(pd.read_csv(path))
    master = pd.concat(frames, ignore_index=True)
    master["date"] = pd.to_datetime(master["date"])
    for column in NASA_POWER_PARAMS:
        master[column] = pd.to_numeric(master[column], errors="coerce")
    return master


def monthly(master):
    """Create monthly weather and sunlight summaries."""
    group_cols = ["name", "region", "lat", "lon", "elevation_m", "category", "year", "month"]
    grouped = master.groupby(group_cols, as_index=False)
    agg = {column: "sum" if column in PRECIP_SUM_PARAMS else "mean" for column in NASA_POWER_PARAMS}
    monthly_df = grouped.agg(agg)
    monthly_df = monthly_df.rename(columns={"PRECTOTCORR": "PRECTOTCORR_sum"})
    monthly_df["days"] = master.groupby(["name", "year", "month"])["date"].count().reset_index(drop=True)
    return monthly_df


def annual(master):
    """Create yearly weather and sunlight summaries."""
    group_cols = ["name", "region", "lat", "lon", "elevation_m", "category", "year"]
    grouped = master.groupby(group_cols, as_index=False)
    agg = {column: "sum" if column in PRECIP_SUM_PARAMS else "mean" for column in NASA_POWER_PARAMS}
    annual_df = grouped.agg(agg)
    annual_df = annual_df.rename(columns={"PRECTOTCORR": "PRECTOTCORR_sum"})
    days_per_year = master.groupby(["name", "year"])["date"].count().reset_index()
    days_per_year = days_per_year.rename(columns={"date": "days"})
    annual_df = annual_df.merge(days_per_year, on=["name", "year"])
    annual_df["GHI_annual_kWh_per_m2"] = annual_df["ALLSKY_SFC_SW_DWN"] * annual_df["days"]
    annual_df["DNI_annual_kWh_per_m2"] = annual_df["ALLSKY_SFC_SW_DNI"] * annual_df["days"]
    return annual_df


def snow_covered_days(master):
    """Count how many days each place keeps a layer of snow that does not melt away each year."""
    frame = master.copy()
    drop = LAPSE_RATE_C_PER_KM * (frame["grid_elevation_m"] - frame["elevation_m"]) / 1000.0
    site_tmax = frame["T2M_MAX"] + drop
    present = frame["SNODP"] >= SNOW_COVER_DAY_CM
    frame["is_snow_day"] = (present & (site_tmax <= SNOW_MELT_TMAX_C)).astype(float)
    per_year = frame.groupby(["name", "year"], as_index=False)["is_snow_day"].sum()
    result = per_year.groupby("name", as_index=False)["is_snow_day"].mean()
    return result.rename(columns={"is_snow_day": "snow_covered_days"})


def period_summary(master, annual_df):
    """Summarize the full period and create a first ranking."""
    summer = master[master["month"].isin(SUMMER_MONTHS)]
    winter = master[master["month"].isin(WINTER_MONTHS)]
    group_cols = ["name", "region", "lat", "lon", "elevation_m", "category"]
    base = master.groupby(group_cols, as_index=False).agg({
        "ALLSKY_SFC_SW_DWN": "mean",
        "ALLSKY_SFC_SW_DNI": "mean",
        "ALLSKY_SFC_SW_DIFF": "mean",
        "ALLSKY_KT": "mean",
        "T2M": "mean",
        "T2M_MAX": "mean",
        "T2M_MIN": "mean",
        "T2MDEW": "mean",
        "TS": "mean",
        "RH2M": "mean",
        "WS2M": "mean",
        "WS10M": "mean",
        "WS50M": "mean",
        "PRECTOTCORR": "sum",
        "PRECSNOLAND": "sum",
        "SNODP": "mean",
        "ALLSKY_SRF_ALB": "mean",
        "CLOUD_AMT": "mean",
        "PS": "mean",
    }).rename(columns={
        "ALLSKY_SFC_SW_DWN": "GHI_daily_mean",
        "ALLSKY_SFC_SW_DNI": "DNI_daily_mean",
        "ALLSKY_SFC_SW_DIFF": "DIF_daily_mean",
        "ALLSKY_KT": "clearness_index_mean",
        "T2M": "T2M_mean",
        "T2M_MAX": "T2M_max_dailyavg",
        "T2M_MIN": "T2M_min_dailyavg",
        "T2MDEW": "T2MDEW_mean",
        "TS": "TS_mean",
        "RH2M": "RH2M_mean",
        "WS2M": "WS2M_mean",
        "WS10M": "WS10M_mean",
        "WS50M": "WS50M_mean",
        "PRECTOTCORR": "precip_total_mm",
        "PRECSNOLAND": "snowfall_total_mm",
        "SNODP": "snow_depth_mean_cm",
        "ALLSKY_SRF_ALB": "surface_albedo_mean",
        "CLOUD_AMT": "cloud_amt_mean_pct",
        "PS": "surface_pressure_mean_kPa",
    })
    summer_stats = summer.groupby("name", as_index=False).agg({
        "T2M_MAX": "mean",
        "ALLSKY_SFC_SW_DWN": "mean",
    }).rename(columns={"T2M_MAX": "T2M_max_JJA_mean", "ALLSKY_SFC_SW_DWN": "GHI_JJA_daily_mean"})
    winter_stats = winter.groupby("name", as_index=False).agg({
        "T2M_MIN": "mean",
        "ALLSKY_SFC_SW_DWN": "mean",
        "SNODP": "mean",
    }).rename(columns={
        "T2M_MIN": "T2M_min_DJF_mean",
        "ALLSKY_SFC_SW_DWN": "GHI_DJF_daily_mean",
        "SNODP": "snow_depth_DJF_mean_cm",
    })
    snow_stats = snow_covered_days(master)
    base = base.merge(summer_stats, on="name").merge(winter_stats, on="name").merge(snow_stats, on="name")
    annual_ghi = annual_df.groupby("name", as_index=False)["GHI_annual_kWh_per_m2"].mean().rename(
        columns={"GHI_annual_kWh_per_m2": "GHI_annual_mean_kWh_per_m2"})
    annual_dni = annual_df.groupby("name", as_index=False)["DNI_annual_kWh_per_m2"].mean().rename(
        columns={"DNI_annual_kWh_per_m2": "DNI_annual_mean_kWh_per_m2"})
    base = base.merge(annual_ghi, on="name").merge(annual_dni, on="name")

    def zscore(series):
        """Scale one list so values can be compared fairly."""
        values = pd.to_numeric(series, errors="coerce")
        spread = values.std(ddof=0)
        if spread == 0 or np.isnan(spread):
            return pd.Series([0.0] * len(values), index=values.index)
        return (values - values.mean()) / spread

    base["pv_suitability_score"] = (
        zscore(base["GHI_annual_mean_kWh_per_m2"])
        + zscore(-base["T2M_max_JJA_mean"])
        + zscore(base["WS10M_mean"])
    ).round(3)
    base = base.sort_values("pv_suitability_score", ascending=False).reset_index(drop=True)
    base.insert(0, "rank", base.index + 1)
    return base


def rename_legacy_outputs():
    """Move old output names to the current names when needed."""
    legacy = legacy_master_path()
    if os.path.exists(legacy) and not os.path.exists(MASTER_DAILY_CSV):
        os.rename(legacy, MASTER_DAILY_CSV)
    legacy_summary = os.path.join(os.path.dirname(MASTER_DAILY_CSV), "armenia_solar_five_year_summary.csv")
    if os.path.exists(legacy_summary) and not os.path.exists(PERIOD_SUMMARY_CSV):
        os.rename(legacy_summary, PERIOD_SUMMARY_CSV)


def main():
    """Write the study tables used by later steps."""
    rename_legacy_outputs()
    print("Loading per city CSV files ...")
    master = load_master()
    print("  master: {} rows x {} cols, {} cities".format(
        master.shape[0], master.shape[1], master["name"].nunique()))
    master.to_csv(MASTER_DAILY_CSV, index=False)
    print("  wrote", MASTER_DAILY_CSV)
    monthly_df = monthly(master)
    monthly_df.to_csv(MONTHLY_CSV, index=False)
    print("  wrote", MONTHLY_CSV, "({} rows)".format(len(monthly_df)))
    annual_df = annual(master)
    annual_df.to_csv(ANNUAL_CSV, index=False)
    print("  wrote", ANNUAL_CSV, "({} rows)".format(len(annual_df)))
    summary_df = period_summary(master, annual_df)
    summary_df.to_csv(PERIOD_SUMMARY_CSV, index=False)
    print("  wrote", PERIOD_SUMMARY_CSV, "({} rows)".format(len(summary_df)))
    print("\nTop 10 locations by PV suitability score:")
    show_cols = [
        "rank", "name", "region", "elevation_m", "GHI_annual_mean_kWh_per_m2",
        "T2M_max_JJA_mean", "WS10M_mean", "clearness_index_mean", "pv_suitability_score",
    ]
    print(summary_df[show_cols].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
