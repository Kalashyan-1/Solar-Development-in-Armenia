"""Estimate how much solar power each place can produce."""

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from defines import (
    ALBEDO,
    ALBEDO_MAX,
    ALBEDO_MIN,
    DAYS_PER_MONTH,
    ETA_BOS,
    GAMMA,
    HOURS_PER_YEAR,
    LAPSE_RATE_C_PER_KM,
    MASTER_DAILY_CSV,
    PV_YIELD_BY_SITE_CSV,
    PV_YIELD_BY_SITE_YEAR_CSV,
    PV_YIELD_MONTHLY_CSV,
    SNOW_COVER_DAY_CM,
    SNOW_DEPTH_FULL_CM,
    SNOW_DEPTH_START_CM,
    SNOW_MELT_TMAX_C,
    SNOW_SHED_MAX,
    SNOW_SHED_TILT_MAX,
    SNOW_SHED_TILT_MIN,
    TILT_MAX,
    TILT_MIN,
    U0,
    U1,
)


def solar_daily_geometry(lat_deg, doy):
    """Describe the daily path of the sun for one place."""
    decl = 23.45 * np.sin(np.deg2rad(360.0 * (284 + doy) / 365.0))
    phi = np.deg2rad(lat_deg)
    decl_rad = np.deg2rad(decl)
    cosine = -np.tan(phi) * np.tan(decl_rad)
    cosine = np.clip(cosine, -1.0, 1.0)
    omega_s = np.arccos(cosine)
    daylight = (2.0 / 15.0) * np.rad2deg(omega_s)
    return decl, omega_s, daylight


def rb_daily(lat_deg, decl_deg, beta_deg, omega_s):
    """Measure how much direct sunlight reaches a tilted panel."""
    phi = np.deg2rad(lat_deg)
    decl_rad = np.deg2rad(decl_deg)
    beta_rad = np.deg2rad(beta_deg)
    cosine_tilt = -np.tan(phi - beta_rad) * np.tan(decl_rad)
    cosine_tilt = np.clip(cosine_tilt, -1.0, 1.0)
    omega_st = np.minimum(omega_s, np.arccos(cosine_tilt))
    numerator = (
        np.cos(phi - beta_rad) * np.cos(decl_rad) * np.sin(omega_st)
        + omega_st * np.sin(phi - beta_rad) * np.sin(decl_rad)
    )
    denominator = (
        np.cos(phi) * np.cos(decl_rad) * np.sin(omega_s)
        + omega_s * np.sin(phi) * np.sin(decl_rad)
    )
    denominator = np.where(np.abs(denominator) < 1e-6, np.nan, denominator)
    return np.clip(numerator / denominator, 0.0, 5.0)


def poa_daily(ghi, diffuse, lat, decl, omega_s, beta, albedo):
    """Estimate daily sunlight on a panel surface."""
    beam = np.clip(ghi - diffuse, 0.0, None)
    rb = rb_daily(lat, decl, beta, omega_s)
    beta_rad = np.deg2rad(beta)
    poa = (
        beam * rb
        + diffuse * (1.0 + np.cos(beta_rad)) / 2.0
        + ghi * albedo * (1.0 - np.cos(beta_rad)) / 2.0
    )
    return np.clip(poa, 0.0, None)


def add_geometry(df):
    """Add sun path values and the measured ground reflection for each day."""
    frame = df.copy()
    frame["doy"] = pd.to_datetime(frame["date"]).dt.dayofyear
    decl, omega_s, daylight = solar_daily_geometry(frame["lat"].values, frame["doy"].values)
    frame["_decl"] = decl
    frame["_omega_s"] = omega_s
    frame["_daylight_h"] = daylight
    measured = pd.to_numeric(frame.get("ALLSKY_SRF_ALB"), errors="coerce")
    measured = measured.fillna(ALBEDO).clip(ALBEDO_MIN, ALBEDO_MAX)
    frame["_albedo"] = measured.values
    return frame


def site_temperature(grid_temp, grid_elev, site_elev):
    """Adjust the grid temperature to the true height of each place with a standard lapse rate."""
    drop = LAPSE_RATE_C_PER_KM * (np.asarray(grid_elev, dtype=float) - np.asarray(site_elev, dtype=float)) / 1000.0
    return np.asarray(grid_temp, dtype=float) + drop


def snow_loss_fraction(snow_depth_cm, tilt_deg, site_tmax):
    """Estimate the share of daily energy lost when snow sits on the panels and cannot melt away."""
    depth = np.nan_to_num(np.asarray(snow_depth_cm, dtype=float), nan=0.0)
    span = SNOW_DEPTH_FULL_CM - SNOW_DEPTH_START_CM
    coverage = np.clip((depth - SNOW_DEPTH_START_CM) / span, 0.0, 1.0)
    stays = (np.asarray(site_tmax, dtype=float) <= SNOW_MELT_TMAX_C).astype(float)
    tilt_span = SNOW_SHED_TILT_MAX - SNOW_SHED_TILT_MIN
    tilt = np.asarray(tilt_deg, dtype=float)
    shed = np.clip((tilt - SNOW_SHED_TILT_MIN) / tilt_span, 0.0, 1.0) * SNOW_SHED_MAX
    return coverage * stays * (1.0 - shed)


def optimal_tilt(df):
    """Find the panel angle that gives the most yearly energy."""
    tilts = np.arange(TILT_MIN, TILT_MAX + 1, 1)
    ghi = df["ALLSKY_SFC_SW_DWN"].values
    diffuse = df["ALLSKY_SFC_SW_DIFF"].values
    lat = df["lat"].values
    decl = df["_decl"].values
    omega_s = df["_omega_s"].values
    albedo = df["_albedo"].values
    names = df["name"].values
    best_tilt = {}
    best_sum = {}
    for beta in tilts:
        poa = poa_daily(ghi, diffuse, lat, decl, omega_s, float(beta), albedo)
        totals = pd.Series(poa).groupby(names).sum()
        for name, total in totals.items():
            if name not in best_sum or total > best_sum[name]:
                best_sum[name] = total
                best_tilt[name] = float(beta)
    return best_tilt


def cell_temperature(poa_daily_kwh, daylight_h, t2m, t2m_max, wind):
    """Estimate panel heat from sunlight, air temperature, and wind."""
    daylight_h = np.clip(daylight_h, 6.0, 16.0)
    irradiance = poa_daily_kwh * 1000.0 / daylight_h
    air_day = 0.5 * (t2m + t2m_max)
    temperature = air_day + irradiance / (U0 + U1 * np.clip(wind, 0.0, None))
    return temperature, irradiance


def main():
    """Create the solar energy tables used by the study."""
    print("Loading master daily dataset ...")
    df = add_geometry(pd.read_csv(MASTER_DAILY_CSV))
    print("Optimising fixed tilt per site ...")
    tilt_map = optimal_tilt(df)
    df["opt_tilt"] = df["name"].map(tilt_map)
    print("Computing plane of array energy and yield ...")
    df["POA"] = poa_daily(
        df["ALLSKY_SFC_SW_DWN"].values,
        df["ALLSKY_SFC_SW_DIFF"].values,
        df["lat"].values,
        df["_decl"].values,
        df["_omega_s"].values,
        df["opt_tilt"].values,
        df["_albedo"].values,
    )
    t_cell, _ = cell_temperature(
        df["POA"].values,
        df["_daylight_h"].values,
        df["T2M"].values,
        df["T2M_MAX"].values,
        df["WS10M"].values,
    )
    df["T_cell"] = t_cell
    df["temp_derate"] = 1.0 + GAMMA * (df["T_cell"] - 25.0)
    df["E_temp"] = df["POA"] * df["temp_derate"]
    df["E_gross"] = df["E_temp"] * ETA_BOS
    print("Applying measured snow cover losses ...")
    site_tmax = site_temperature(df["T2M_MAX"].values, df["grid_elevation_m"].values, df["elevation_m"].values)
    df["snow_loss"] = snow_loss_fraction(df["SNODP"].values, df["opt_tilt"].values, site_tmax)
    df["E_net"] = df["E_gross"] * (1.0 - df["snow_loss"])
    snow_present = pd.to_numeric(df["SNODP"], errors="coerce") >= SNOW_COVER_DAY_CM
    df["snow_day"] = (snow_present & (site_tmax <= SNOW_MELT_TMAX_C)).astype(float)
    yearly = (
        df.groupby(["name", "year"])
        .agg(
            POA_year=("POA", "sum"),
            GHI_year=("ALLSKY_SFC_SW_DWN", "sum"),
            E_gross_year=("E_gross", "sum"),
            E_year=("E_net", "sum"),
            snow_days_year=("snow_day", "sum"),
        )
        .reset_index()
    )
    site_year = (
        yearly.groupby("name")
        .agg(
            POA_annual=("POA_year", "mean"),
            GHI_annual=("GHI_year", "mean"),
            specific_yield_gross=("E_gross_year", "mean"),
            specific_yield=("E_year", "mean"),
            yield_std=("E_year", "std"),
            snow_covered_days=("snow_days_year", "mean"),
        )
        .reset_index()
    )
    site_year["snow_loss_pct"] = 100.0 * (1.0 - site_year["specific_yield"] / site_year["specific_yield_gross"])
    thermal = (
        df.groupby("name")
        .agg(POA_sum=("POA", "sum"), Etemp_sum=("E_temp", "sum"))
        .reset_index()
    )
    thermal["thermal_effect_pct"] = 100.0 * (thermal["Etemp_sum"] / thermal["POA_sum"] - 1.0)
    meta = (
        df.groupby("name")
        .agg(
            region=("region", "first"),
            lat=("lat", "first"),
            lon=("lon", "first"),
            elevation_m=("elevation_m", "first"),
            category=("category", "first"),
            opt_tilt=("opt_tilt", "first"),
            T_cell_mean=("T_cell", "mean"),
        )
        .reset_index()
    )
    site = meta.merge(site_year, on="name").merge(thermal[["name", "thermal_effect_pct"]], on="name")
    site["transposition_gain_pct"] = 100.0 * (site["POA_annual"] / site["GHI_annual"] - 1.0)
    site["capacity_factor_pct"] = 100.0 * site["specific_yield"] / HOURS_PER_YEAR
    site["yield_cv_pct"] = 100.0 * site["yield_std"] / site["specific_yield"]
    yearly_out = yearly.merge(meta[["name", "region"]], on="name")
    yearly_out = yearly_out.rename(columns={"E_year": "specific_yield"})
    yearly_out[["name", "region", "year", "GHI_year", "POA_year", "specific_yield"]].round(2).to_csv(
        PV_YIELD_BY_SITE_YEAR_CSV, index=False
    )
    site = site.sort_values("specific_yield", ascending=False).reset_index(drop=True)
    site.insert(0, "yield_rank", site.index + 1)
    columns = [
        "yield_rank", "name", "region", "lat", "lon", "elevation_m", "category",
        "opt_tilt", "GHI_annual", "POA_annual", "transposition_gain_pct",
        "T_cell_mean", "thermal_effect_pct", "specific_yield_gross", "specific_yield",
        "snow_loss_pct", "snow_covered_days", "capacity_factor_pct", "yield_cv_pct",
    ]
    site[columns].round(3).to_csv(PV_YIELD_BY_SITE_CSV, index=False)
    print("  wrote", PV_YIELD_BY_SITE_CSV)
    monthly = (
        df.groupby(["name", "region", "month"])
        .agg(
            POA=("POA", "mean"),
            GHI=("ALLSKY_SFC_SW_DWN", "mean"),
            E=("E_net", "mean"),
            E_gross=("E_gross", "mean"),
            T2M=("T2M", "mean"),
            T_cell=("T_cell", "mean"),
        )
        .reset_index()
    )
    monthly["POA_month"] = monthly["POA"] * monthly["month"].map(DAYS_PER_MONTH)
    monthly["E_month"] = monthly["E"] * monthly["month"].map(DAYS_PER_MONTH)
    monthly.round(3).to_csv(PV_YIELD_MONTHLY_CSV, index=False)
    print("  wrote", PV_YIELD_MONTHLY_CSV)
    show = [
        "yield_rank", "name", "region", "elevation_m", "opt_tilt",
        "specific_yield_gross", "specific_yield", "snow_loss_pct",
        "snow_covered_days", "capacity_factor_pct",
    ]
    print("\nTop 12 sites by specific yield (kWh/kWp/yr):")
    print(site[show].head(12).to_string(index=False))
    print("\nBottom 5:")
    print(site[show].tail(5).to_string(index=False))


if __name__ == "__main__":
    main()
