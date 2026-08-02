"""Download daily climate records for every study location."""

import csv
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from defines import (
    DAILY_DIR,
    NASA_POWER_API,
    NASA_POWER_BACKOFF_S,
    NASA_POWER_COMMUNITY,
    NASA_POWER_END,
    NASA_POWER_FETCH_DELAY_S,
    NASA_POWER_PARAMS,
    NASA_POWER_RETRIES,
    NASA_POWER_START,
    RAW_DIR,
    fetch_manifest_matches,
    write_fetch_manifest,
)
from locations import to_dicts


def fetch_one(lat, lon, retries=NASA_POWER_RETRIES, backoff=NASA_POWER_BACKOFF_S):
    """Download daily weather and sunlight data for one place."""
    query = {
        "parameters": ",".join(NASA_POWER_PARAMS),
        "community": NASA_POWER_COMMUNITY,
        "longitude": "{:.4f}".format(lon),
        "latitude": "{:.4f}".format(lat),
        "start": NASA_POWER_START,
        "end": NASA_POWER_END,
        "format": "JSON",
    }
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(NASA_POWER_API, params=query, timeout=90)
            if response.status_code == 200:
                return response.json()
            last_err = "HTTP {}: {}".format(response.status_code, response.text[:200])
        except requests.RequestException as exc:
            last_err = str(exc)
        time.sleep(backoff * attempt)
    raise RuntimeError("NASA POWER fetch failed after {} tries: {}".format(retries, last_err))


def json_to_rows(loc, payload):
    """Turn one downloaded response into daily table rows."""
    props = payload["properties"]["parameter"]
    coords = payload["geometry"]["coordinates"]
    grid_elev = coords[2] if len(coords) >= 3 else None
    dates = sorted(props[NASA_POWER_PARAMS[0]].keys())
    rows = []
    for day in dates:
        row = {
            "name": loc["name"],
            "region": loc["region"],
            "lat": loc["lat"],
            "lon": loc["lon"],
            "elevation_m": loc["elevation_m"],
            "grid_elevation_m": grid_elev,
            "category": loc["category"],
            "date": "{}-{}-{}".format(day[:4], day[4:6], day[6:8]),
            "year": int(day[:4]),
            "month": int(day[4:6]),
            "day": int(day[6:8]),
        }
        for param in NASA_POWER_PARAMS:
            value = props.get(param, {}).get(day)
            if value is None or value in (-999, -999.0):
                row[param] = ""
            else:
                row[param] = value
        rows.append(row)
    return rows


def write_csv(path, rows):
    """Save rows in a simple table file."""
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Refresh daily data files for all study locations."""
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(DAILY_DIR, exist_ok=True)
    locs = to_dicts()
    force_refetch = not fetch_manifest_matches()
    if force_refetch:
        print("Fetch settings changed; refetching full window {} to {}".format(
            NASA_POWER_START, NASA_POWER_END))
    print("Fetching NASA POWER daily {}-{} for {} locations".format(
        NASA_POWER_START, NASA_POWER_END, len(locs)))
    for index, loc in enumerate(locs, 1):
        raw_path = os.path.join(RAW_DIR, "{}.json".format(loc["name"]))
        daily_path = os.path.join(DAILY_DIR, "{}.csv".format(loc["name"]))
        if not force_refetch and os.path.exists(raw_path) and os.path.exists(daily_path):
            print("[{}/{}] {:<20s} SKIP (cached)".format(index, len(locs), loc["name"]))
            continue
        started = time.time()
        try:
            payload = fetch_one(loc["lat"], loc["lon"])
        except Exception as exc:
            print("[{}/{}] {:<20s} FAIL: {}".format(index, len(locs), loc["name"], exc))
            continue
        with open(raw_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
        rows = json_to_rows(loc, payload)
        write_csv(daily_path, rows)
        elapsed = time.time() - started
        print("[{}/{}] {:<20s} OK  {:>4d} rows in {:.1f}s".format(
            index, len(locs), loc["name"], len(rows), elapsed))
        time.sleep(NASA_POWER_FETCH_DELAY_S)
    write_fetch_manifest()


if __name__ == "__main__":
    main()
