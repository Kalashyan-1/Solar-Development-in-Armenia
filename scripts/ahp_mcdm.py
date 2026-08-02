"""Rank locations by combining energy and climate evidence."""

import os
import sys

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from defines import (
    AHP_PAIRWISE_CSV,
    AHP_WEIGHTS_CSV,
    BALANCED_PERSPECTIVE,
    CRITERIA,
    CRIT_LABEL,
    CRITERIA_MATRIX_CSV,
    KMEANS_CLUSTERS,
    KMEANS_RANDOM_STATE,
    MASTER_DAILY_CSV,
    MICROZONE_LABELS,
    MICROZONES_CSV,
    PERSPECTIVES,
    PERSPECTIVE_RANKING_CSV,
    PV_YIELD_BY_SITE_CSV,
    RI_TABLE,
    SAATY_MATRIX,
    SENSITIVITY_CSV,
    SUITABILITY_RANKING_CSV,
    SUMMER_MONTHS,
)


def ahp_weights(matrix):
    """Turn expert choices into criterion weights."""
    values, vectors = np.linalg.eig(matrix)
    index = np.argmax(values.real)
    weights = np.abs(vectors[:, index].real)
    weights = weights / weights.sum()
    lam_max = values.real[index]
    size = matrix.shape[0]
    ci = (lam_max - size) / (size - 1)
    cr = ci / RI_TABLE[size]
    return weights, lam_max, ci, cr


def build_criteria():
    """Gather the evidence used to rank each place."""
    site = pd.read_csv(PV_YIELD_BY_SITE_CSV)
    daily = pd.read_csv(MASTER_DAILY_CSV)
    clearness = daily.groupby("name")["ALLSKY_KT"].mean().rename("KT_mean")
    wind = daily.groupby("name")["WS10M"].mean().rename("WS10M_mean")
    summer = daily[daily["month"].isin(SUMMER_MONTHS)]
    summer_tmax = summer.groupby("name")["T2M_MAX"].mean().rename("T2M_MAX_JJA")
    frame = (
        site.merge(clearness, on="name")
        .merge(wind, on="name")
        .merge(summer_tmax, on="name")
    )
    frame["C1_yield"] = frame["specific_yield"]
    frame["C2_clearness"] = frame["KT_mean"]
    frame["C3_reliability"] = 100.0 - frame["yield_cv_pct"]
    frame["C4_thermal"] = -frame["T2M_MAX_JJA"]
    frame["C5_wind"] = frame["WS10M_mean"]
    frame["C6_lowsnow"] = -frame["snow_covered_days"]
    return frame


def minmax(column):
    """Put one score on a fair comparison scale."""
    low, high = column.min(), column.max()
    if high - low < 1e-12:
        return pd.Series(np.ones(len(column)), index=column.index)
    return (column - low) / (high - low)


def perspective_ranking(frame, norm_matrix, balanced_weights):
    """Rank every place under several decision viewpoints and blend them into one agreed order."""
    scored = pd.DataFrame({"name": frame["name"].values, "region": frame["region"].values})
    profiles = dict(PERSPECTIVES)
    profiles[BALANCED_PERSPECTIVE] = list(balanced_weights)
    rank_columns = []
    for label, weight in profiles.items():
        weight = np.array(weight, dtype=float)
        weight = weight / weight.sum()
        score = 100.0 * (norm_matrix @ weight)
        column = "rank_" + label.split()[0].lower()
        scored[column] = pd.Series(score).rank(ascending=False, method="min").astype(int).values
        rank_columns.append(column)
    scored["consensus_rank"] = scored[rank_columns].mean(axis=1).rank(method="min").astype(int)
    scored = scored.sort_values("consensus_rank").reset_index(drop=True)
    return scored


def main():
    """Create the final ranking and grouped solar zones."""
    saaty = np.array(SAATY_MATRIX, dtype=float)
    weights, lam, ci, cr = ahp_weights(saaty)
    print("AHP lambda_max = {:.4f}  CI = {:.4f}  CR = {:.4f}  ({})".format(
        lam, ci, cr, "CONSISTENT" if cr < 0.10 else "INCONSISTENT"))
    for code, weight in zip(CRITERIA, weights):
        print("  {:16s} {:>6.3f}".format(CRIT_LABEL[code], weight))
    pd.DataFrame(saaty, index=CRITERIA, columns=CRITERIA).to_csv(AHP_PAIRWISE_CSV)
    pd.DataFrame({
        "criterion": [CRIT_LABEL[c] for c in CRITERIA],
        "code": CRITERIA,
        "weight": np.round(weights, 4),
    }).to_csv(AHP_WEIGHTS_CSV, index=False)
    frame = build_criteria()
    norm = pd.DataFrame({code: minmax(frame[code]) for code in CRITERIA})
    for code in CRITERIA:
        frame[code + "_n"] = norm[code]
    frame["CSSI"] = 100.0 * (norm[CRITERIA].values @ weights)
    frame = frame.sort_values("CSSI", ascending=False).reset_index(drop=True)
    frame.insert(0, "rank", frame.index + 1)
    keep = (
        ["rank", "name", "region", "lat", "lon", "elevation_m", "opt_tilt",
         "specific_yield_gross", "specific_yield", "snow_loss_pct", "snow_covered_days",
         "capacity_factor_pct", "KT_mean", "yield_cv_pct",
         "T2M_MAX_JJA", "WS10M_mean"]
        + CRITERIA + [code + "_n" for code in CRITERIA] + ["CSSI"]
    )
    frame[keep].round(4).to_csv(SUITABILITY_RANKING_CSV, index=False)
    frame[["name", "region"] + CRITERIA + [code + "_n" for code in CRITERIA]].round(4).to_csv(
        CRITERIA_MATRIX_CSV, index=False
    )
    print("\nTop 12 by Composite Solar Suitability Index:")
    print(frame[["rank", "name", "region", "specific_yield", "capacity_factor_pct", "CSSI"]].head(12).to_string(index=False))
    norm_matrix = frame[[code + "_n" for code in CRITERIA]].values
    perspectives = perspective_ranking(frame, norm_matrix, weights)
    perspectives.to_csv(PERSPECTIVE_RANKING_CSV, index=False)
    print("\nTop 12 by consensus across decision perspectives:")
    print(perspectives.head(12).to_string(index=False))
    others = weights[1:] / weights[1:].sum()
    rows = []
    top_watch = frame["name"].head(8).tolist()
    for w1 in np.round(np.arange(0.20, 0.61, 0.05), 2):
        weight_vector = np.concatenate([[w1], others * (1 - w1)])
        score = 100.0 * (norm_matrix @ weight_vector)
        ranked = pd.DataFrame({"name": frame["name"], "score": score})
        ranked = ranked.sort_values("score", ascending=False).reset_index(drop=True)
        ranked["r"] = ranked.index + 1
        rank_of = dict(zip(ranked["name"], ranked["r"]))
        row = {"w_C1": w1}
        for name in top_watch:
            row[name] = rank_of[name]
        rows.append(row)
    sensitivity = pd.DataFrame(rows)
    sensitivity.to_csv(SENSITIVITY_CSV, index=False)
    print("\nSensitivity of top site ranks to the energy yield weight:")
    print(sensitivity.to_string(index=False))
    features = ["specific_yield", "KT_mean", "T2M_MAX_JJA", "WS10M_mean", "elevation_m", "yield_cv_pct"]
    matrix = StandardScaler().fit_transform(frame[features].values)
    model = KMeans(n_clusters=KMEANS_CLUSTERS, n_init=10, random_state=KMEANS_RANDOM_STATE).fit(matrix)
    frame["cluster"] = model.labels_
    order = frame.groupby("cluster")["specific_yield"].mean().sort_values(ascending=False).index.tolist()
    zone_map = {cluster: MICROZONE_LABELS[index] for index, cluster in enumerate(order)}
    frame["microzone"] = frame["cluster"].map(zone_map)
    frame[["name", "region", "lat", "lon", "elevation_m", "specific_yield", "CSSI", "cluster", "microzone"]].to_csv(
        MICROZONES_CSV, index=False
    )
    print("\nSolar micro zones:")
    print(frame.groupby("microzone").agg(
        n=("name", "count"),
        mean_yield=("specific_yield", "mean"),
        mean_CSSI=("CSSI", "mean"),
    ).round(1).to_string())


if __name__ == "__main__":
    main()
