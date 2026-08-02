"""Compare the model results with trusted reference values."""

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from defines import (
    CALIBRATED_YIELD_CSV,
    CALIBRATION_FACTOR_CSV,
    PVSYST_GWH,
    PVSYST_KWP,
    PV_YIELD_BY_SITE_CSV,
    SREP_REFERENCES,
    VALIDATION_COMPARISON_CSV,
    VALIDATION_METRICS_CSV,
)


def metrics(model, reference):
    """Measure how far model results are from reference values."""
    model_values = np.asarray(model, float)
    reference_values = np.asarray(reference, float)
    error = model_values - reference_values
    mbe = error.mean()
    mae = np.abs(error).mean()
    rmse = np.sqrt((error ** 2).mean())
    mape = np.abs(error / reference_values).mean() * 100.0
    correlation = np.corrcoef(model_values, reference_values)[0, 1] if len(model_values) > 1 else float("nan")
    return {"MBE": mbe, "MAE": mae, "RMSE": rmse, "MAPE": mape, "r": correlation}


def main():
    """Create validation tables and a correction factor."""
    site = pd.read_csv(PV_YIELD_BY_SITE_CSV).set_index("name")
    pvsyst = {name: value * 1e6 / PVSYST_KWP for name, value in PVSYST_GWH.items()}
    rows = []
    for name, reference in SREP_REFERENCES.items():
        rows.append({
            "reference": "SREP ground station",
            "location": name,
            "model_kWh_per_kWp": round(float(site.loc[name, "specific_yield_gross"]), 1),
            "reference_kWh_per_kWp": float(reference),
        })
    for name, reference in pvsyst.items():
        rows.append({
            "reference": "PVsyst 5 MW",
            "location": name,
            "model_kWh_per_kWp": round(float(site.loc[name, "specific_yield_gross"]), 1),
            "reference_kWh_per_kWp": round(float(reference), 1),
        })
    comparison = pd.DataFrame(rows)
    comparison["error"] = (comparison["model_kWh_per_kWp"] - comparison["reference_kWh_per_kWp"]).round(1)
    comparison["pct_error"] = (100.0 * comparison["error"] / comparison["reference_kWh_per_kWp"]).round(2)
    comparison.to_csv(VALIDATION_COMPARISON_CSV, index=False)
    print("Validation comparison:")
    print(comparison.to_string(index=False))
    all_metrics = metrics(comparison["model_kWh_per_kWp"], comparison["reference_kWh_per_kWp"])
    srep_mask = comparison["reference"] == "SREP ground station"
    pvsyst_mask = comparison["reference"] == "PVsyst 5 MW"
    srep_metrics = metrics(comparison.loc[srep_mask, "model_kWh_per_kWp"], comparison.loc[srep_mask, "reference_kWh_per_kWp"])
    pvsyst_metrics = metrics(comparison.loc[pvsyst_mask, "model_kWh_per_kWp"], comparison.loc[pvsyst_mask, "reference_kWh_per_kWp"])
    stats = pd.DataFrame({
        "subset": ["All (7)", "SREP (4)", "PVsyst (3)"],
        **{key: [round(all_metrics[key], 2), round(srep_metrics[key], 2), round(pvsyst_metrics[key], 2)]
           for key in ["MBE", "MAE", "RMSE", "MAPE", "r"]},
    })
    stats.to_csv(VALIDATION_METRICS_CSV, index=False)
    print("\nError metrics:")
    print(stats.to_string(index=False))
    srep = comparison[srep_mask]
    calibration_factor = srep["reference_kWh_per_kWp"].sum() / srep["model_kWh_per_kWp"].sum()
    print("\nSatellite to ground calibration factor: {:.4f}".format(calibration_factor))
    calibrated = site.reset_index()[["name", "region", "specific_yield_gross", "specific_yield"]].copy()
    calibrated["specific_yield_calibrated"] = (calibrated["specific_yield_gross"] * calibration_factor).round(1)
    calibrated = calibrated.sort_values("specific_yield_calibrated", ascending=False)
    calibrated.to_csv(CALIBRATED_YIELD_CSV, index=False)
    pd.DataFrame({"calibration_factor": [round(calibration_factor, 4)]}).to_csv(CALIBRATION_FACTOR_CSV, index=False)
    print("Top 5 calibrated specific yields:")
    print(calibrated.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
