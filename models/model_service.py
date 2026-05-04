import json
import joblib
import numpy as np
from collections import defaultdict


ARTIFACT_DIR = "artifacts"

model = joblib.load(f"{ARTIFACT_DIR}/isolation_forest.joblib")
scaler = joblib.load(f"{ARTIFACT_DIR}/scaler.joblib")

with open(f"{ARTIFACT_DIR}/runtime_config.json") as f:
    config = json.load(f)

FEATURES = config["features"]
THRESHOLD = config["threshold"]
SCORE_MIN = config["score_min"]
SCORE_MAX = config["score_max"]


def build_X(rows):
    X = []

    for row in rows:
        r = []

        for f in FEATURES:
            val = row.get(f, 0)

            if f in ["gap_z", "density_z"]:
                val = max(min(val, 10), -10)

            if f in ["acceleration", "churn_spike"]:
                val = np.log1p(max(val, 0))
                val = min(val, 8)

            r.append(val)

        X.append(r)

    return np.array(X)


def normalize_runtime(scores):
    return (scores - SCORE_MIN) / (SCORE_MAX - SCORE_MIN + 1e-6)


def score_rows(rows):
    if not rows:
        return np.array([])

    X = build_X(rows)
    X_s = scaler.transform(X)

    raw_scores = -model.decision_function(X_s)
    scores = normalize_runtime(raw_scores)

    return scores


def aggregate_package_scores(rows, scores):
    package_scores = defaultdict(list)

    for i, row in enumerate(rows):
        package_scores[row["package"]].append(scores[i])

    final_scores = {}

    for pkg, s in package_scores.items():
        s = np.array(s)

        mean_score = np.mean(s)
        top_mean = np.mean(np.sort(s)[-max(2, int(len(s) * 0.2)):])

        final_scores[pkg] = (
            0.6 * mean_score +
            0.4 * top_mean
        )

    return final_scores


def risk_label(score):
    if score is None:
        return "Unknown"

    if score > THRESHOLD + 0.2:
        return "High Risk"

    if score > THRESHOLD:
        return "Suspicious"

    return "Safe"