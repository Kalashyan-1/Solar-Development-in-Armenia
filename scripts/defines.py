"""Keep shared project settings in one place."""

import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
DAILY_DIR = os.path.join(DATA_DIR, "daily")
FIG_DIR = os.path.join(ROOT, "paper", "figures")
FIG_PNG_DIR = os.path.join(FIG_DIR, "png")
PRESENTATION_PPTX = os.path.join(ROOT, "paper", "presentation.pptx")

LOCATIONS_CSV = os.path.join(DATA_DIR, "locations.csv")
MASTER_DAILY_CSV = os.path.join(DATA_DIR, "armenia_solar_daily.csv")
MONTHLY_CSV = os.path.join(DATA_DIR, "armenia_solar_monthly.csv")
ANNUAL_CSV = os.path.join(DATA_DIR, "armenia_solar_annual.csv")
PERIOD_SUMMARY_CSV = os.path.join(DATA_DIR, "armenia_solar_period_summary.csv")
PV_YIELD_BY_SITE_CSV = os.path.join(DATA_DIR, "pv_yield_by_site.csv")
PV_YIELD_BY_SITE_YEAR_CSV = os.path.join(DATA_DIR, "pv_yield_by_site_year.csv")
PV_YIELD_MONTHLY_CSV = os.path.join(DATA_DIR, "pv_yield_monthly.csv")
AHP_PAIRWISE_CSV = os.path.join(DATA_DIR, "ahp_pairwise_matrix.csv")
AHP_WEIGHTS_CSV = os.path.join(DATA_DIR, "ahp_weights.csv")
CRITERIA_MATRIX_CSV = os.path.join(DATA_DIR, "criteria_matrix.csv")
SUITABILITY_RANKING_CSV = os.path.join(DATA_DIR, "suitability_ranking.csv")
SENSITIVITY_CSV = os.path.join(DATA_DIR, "sensitivity_analysis.csv")
MICROZONES_CSV = os.path.join(DATA_DIR, "solar_microzones.csv")
VALIDATION_COMPARISON_CSV = os.path.join(DATA_DIR, "validation_comparison.csv")
VALIDATION_METRICS_CSV = os.path.join(DATA_DIR, "validation_metrics.csv")
CALIBRATED_YIELD_CSV = os.path.join(DATA_DIR, "calibrated_yield.csv")
CALIBRATION_FACTOR_CSV = os.path.join(DATA_DIR, "calibration_factor.csv")
PERSPECTIVE_RANKING_CSV = os.path.join(DATA_DIR, "perspective_ranking.csv")
FETCH_MANIFEST = os.path.join(RAW_DIR, "_fetch_manifest.json")

NASA_POWER_API = "https://power.larc.nasa.gov/api/temporal/daily/point"
NASA_POWER_COMMUNITY = "RE"
NASA_POWER_START = "20200101"
NASA_POWER_END = "20251231"
NASA_POWER_FETCH_DELAY_S = 0.4
NASA_POWER_RETRIES = 4
NASA_POWER_BACKOFF_S = 3.0

NASA_POWER_PARAMS = [
    "ALLSKY_SFC_SW_DWN",
    "ALLSKY_SFC_SW_DNI",
    "ALLSKY_SFC_SW_DIFF",
    "CLRSKY_SFC_SW_DWN",
    "ALLSKY_KT",
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "T2MDEW",
    "TS",
    "RH2M",
    "WS2M",
    "WS10M",
    "WS50M",
    "PRECTOTCORR",
    "PRECSNOLAND",
    "SNODP",
    "ALLSKY_SRF_ALB",
    "CLOUD_AMT",
    "PS",
]

PRECIP_SUM_PARAMS = {"PRECTOTCORR", "PRECSNOLAND"}
SUMMER_MONTHS = (6, 7, 8)
WINTER_MONTHS = (12, 1, 2)

LOCATION_KEYS = ("name", "region", "lat", "lon", "elevation_m", "category", "notes")

ALBEDO = 0.20
ALBEDO_MIN = 0.05
ALBEDO_MAX = 0.90
GAMMA = -0.0035
U0 = 25.0
U1 = 6.84
ETA_BOS = 0.86
TILT_MIN = 10
TILT_MAX = 45

SNOW_DEPTH_START_CM = 1.0
SNOW_DEPTH_FULL_CM = 8.0
SNOW_SHED_TILT_MIN = 10.0
SNOW_SHED_TILT_MAX = 45.0
SNOW_SHED_MAX = 0.70
SNOW_COVER_DAY_CM = 2.0
SNOW_MELT_TMAX_C = 2.0
LAPSE_RATE_C_PER_KM = 6.5

CRITERIA = [
    "C1_yield",
    "C2_clearness",
    "C3_reliability",
    "C4_thermal",
    "C5_wind",
    "C6_lowsnow",
]
CRIT_LABEL = {
    "C1_yield": "Energy yield",
    "C2_clearness": "Resource quality",
    "C3_reliability": "Inter annual reliability",
    "C4_thermal": "Thermal advantage",
    "C5_wind": "Wind cooling",
    "C6_lowsnow": "Low snow risk",
}
SAATY_MATRIX = [
    [1.0, 3.0, 3.0, 5.0, 5.0, 7.0],
    [1 / 3.0, 1.0, 2.0, 3.0, 3.0, 5.0],
    [1 / 3.0, 1 / 2.0, 1.0, 2.0, 3.0, 4.0],
    [1 / 5.0, 1 / 3.0, 1 / 2.0, 1.0, 2.0, 3.0],
    [1 / 5.0, 1 / 3.0, 1 / 3.0, 1 / 2.0, 1.0, 2.0],
    [1 / 7.0, 1 / 5.0, 1 / 4.0, 1 / 3.0, 1 / 2.0, 1.0],
]
RI_TABLE = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45}

PERSPECTIVES = {
    "Energy first": [0.50, 0.20, 0.12, 0.08, 0.05, 0.05],
    "Resource quality": [0.30, 0.38, 0.12, 0.08, 0.06, 0.06],
    "Operational robustness": [0.28, 0.12, 0.20, 0.08, 0.06, 0.26],
}
BALANCED_PERSPECTIVE = "Balanced expert view"

KMEANS_CLUSTERS = 4
KMEANS_RANDOM_STATE = 42
MICROZONE_LABELS = ["Premium", "High", "Moderate", "Marginal"]

SREP_REFERENCES = {
    "YerevanAgro_SREP": 1580,
    "Talin_SREP": 1740,
    "Hrazdan_SREP": 1700,
    "Mets_Masrik_SREP": 1860,
}
PVSYST_GWH = {"Gavar": 8.746, "Meghri": 7.912, "Dilijan": 6.845}
PVSYST_KWP = 5000.0

ZONE_COLORS = {
    "Premium": "#c1272d",
    "High": "#f6921e",
    "Moderate": "#2d9bf0",
    "Marginal": "#8c8c8c",
}

DAYS_PER_MONTH = {1: 31, 2: 28.25, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}
HOURS_PER_YEAR = 8760.0


def fetch_manifest_payload():
    """Describe the current download request."""
    return {
        "start": NASA_POWER_START,
        "end": NASA_POWER_END,
        "community": NASA_POWER_COMMUNITY,
        "parameters": NASA_POWER_PARAMS,
    }


def fetch_manifest_matches():
    """Check if saved downloads already match the request."""
    if not os.path.exists(FETCH_MANIFEST):
        return False
    with open(FETCH_MANIFEST, encoding="utf-8") as handle:
        saved = json.load(handle)
    return saved == fetch_manifest_payload()


def write_fetch_manifest():
    """Save the download request after data is refreshed."""
    os.makedirs(RAW_DIR, exist_ok=True)
    with open(FETCH_MANIFEST, "w", encoding="utf-8") as handle:
        json.dump(fetch_manifest_payload(), handle, indent=2, sort_keys=True)


def legacy_master_path():
    """Give the previous daily data file path."""
    return os.path.join(DATA_DIR, "armenia_solar_daily_2020_2024.csv")
