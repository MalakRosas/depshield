import json
import os
import joblib
import numpy as np
from collections import defaultdict
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import RobustScaler
from explainability.explainability_engine import build_explanations

with open("test_data/final_features.json") as f:
    data = json.load(f)

FEATURES = [
    "gap_z",
    "size_log_diff",
    "density_z",
    "acceleration",
    "instability"
    "churn_ratio",
    "overlap_ratio",
    "new_ratio",
    "churn_spike",
    "burst_churn_flag"
]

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


def normalize(x):
    return (x - x.min()) / (x.max() - x.min() + 1e-6)

def package_level_scores(rows, scores):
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


def package_truth(rows):
    truth = {}
    for row in rows:
        pkg = row["package"]
        if pkg not in truth:
            truth[pkg] = 0
        if row["synthetic"] == 1:
            truth[pkg] = 1

    return truth


normal_packages = sorted({
    r["package"]
    for r in data
    if r["synthetic"] == 0
})

malicious_packages = sorted({
    r["package"]
    for r in data
    if r["synthetic"] == 1
})

normal_train_pkgs, normal_temp_pkgs = train_test_split(
    normal_packages,
    test_size=0.3,
    random_state=42
)

normal_val_pkgs, normal_test_pkgs = train_test_split(
    normal_temp_pkgs,
    test_size=0.5,
    random_state=42
)

normal_train_pkgs = set(normal_train_pkgs)
normal_val_pkgs = set(normal_val_pkgs)
normal_test_pkgs = set(normal_test_pkgs)
malicious_packages = set(malicious_packages)

train_rows = [
    r for r in data
    if r["package"] in normal_train_pkgs and r["synthetic"] == 0
]

val_rows = [
    r for r in data
    if r["package"] in normal_val_pkgs and r["synthetic"] == 0
]

test_rows = [
    r for r in data
    if r["package"] in normal_test_pkgs or r["package"] in malicious_packages
]
X_train = build_X(train_rows)
X_val = build_X(val_rows)
X_test = build_X(test_rows)

scaler = RobustScaler()
X_train_s = scaler.fit_transform(X_train)
X_val_s = scaler.transform(X_val)
X_test_s = scaler.transform(X_test)

iso = IsolationForest(
    n_estimators=300,
    contamination=0.08,
    max_samples=0.8,
    random_state=42
)
iso.fit(X_train_s)

val_scores = -iso.decision_function(X_val_s)
test_scores = -iso.decision_function(X_test_s)
all_scores = np.concatenate([val_scores, test_scores])
all_scores_norm = normalize(all_scores)
val_scores_norm = all_scores_norm[:len(val_scores)]
test_scores_norm = all_scores_norm[len(val_scores):]

val_package_scores = package_level_scores(val_rows, val_scores_norm)
threshold = np.percentile(list(val_package_scores.values()), 80)

test_package_scores = package_level_scores(test_rows, test_scores_norm)
test_truth = package_truth(test_rows)

package_pred = {
    pkg: score > threshold
    for pkg, score in test_package_scores.items()
}

y_true = np.array([
    test_truth[pkg]
    for pkg in test_package_scores
])

y_pred = np.array([
    1 if package_pred[pkg] else 0
    for pkg in test_package_scores
])

tp = ((y_true == 1) & (y_pred == 1)).sum()
fp = ((y_true == 0) & (y_pred == 1)).sum()
fn = ((y_true == 1) & (y_pred == 0)).sum()
tn = ((y_true == 0) & (y_pred == 0)).sum()

recall = tp / (tp + fn + 1e-6)
precision = tp / (tp + fp + 1e-6)
fpr = fp / (fp + tn + 1e-6)

explanations = build_explanations(test_rows, test_scores_norm)

print("\nSPLIT INFO")
print("Train normal packages:", len(normal_train_pkgs))
print("Validation normal packages:", len(normal_val_pkgs))
print("Test normal packages:", len(normal_test_pkgs))
print("Malicious packages:", len(malicious_packages))

print("\nThreshold:", round(threshold, 3))

print("\nTOP RISK PACKAGES WITH EXPLANATIONS")

top_packages = sorted(
    test_package_scores.items(),
    key=lambda x: -x[1]
)[:10]

for pkg, score in top_packages:
    print(f"\nPackage: {pkg}")
    print(f"Score: {round(score, 3)}")
    print(f"True label: {test_truth[pkg]}")

    reasons = explanations.get(pkg, [])

    print("Reasons:")

    if not reasons:
        print("- No strong signals detected")
    else:
        for r in reasons:
            print("-", r)


print("\nREPRESENTATIVE EXAMPLES BY SIGNAL TYPE")

wanted_signals = {
    "size": "Sudden package size increase",
    "burst": "Frequent release bursts",
    "maintainer": "New maintainer identity appeared"
}

shown = set()

for signal_type, signal_text in wanted_signals.items():
    found = False

    for pkg, score in sorted(test_package_scores.items(), key=lambda x: -x[1]):
        if pkg in shown:
            continue

        reasons = explanations.get(pkg, [])

        if any(signal_text in r for r in reasons):
            print(f"\n[{signal_type.upper()} EXAMPLE]")
            print(f"Package: {pkg}")
            print(f"Score: {round(score, 3)}")
            print(f"True label: {test_truth[pkg]}")
            print("Reasons:")

            for r in reasons:
                print("-", r)

            shown.add(pkg)
            found = True
            break

    if not found:
        print(f"\nNo example found for {signal_type}")


print("\nRESULTS")
print("TP:", tp)
print("FP:", fp)
print("FN:", fn)
print("TN:", tn)
print("Recall:", round(recall, 3))
print("Precision:", round(precision, 3))
print("FPR:", round(fpr, 3))


scores_list = list(test_package_scores.values())

print("Min score:", min(scores_list))
print("Max score:", max(scores_list))
print("Mean score:", np.mean(scores_list))
print("Median score:", np.median(scores_list))

ARTIFACT_DIR = "artifacts"
os.makedirs(ARTIFACT_DIR, exist_ok=True)
joblib.dump(iso, f"{ARTIFACT_DIR}/isolation_forest.joblib")
joblib.dump(scaler, f"{ARTIFACT_DIR}/scaler.joblib")
runtime_config = {
    "features": FEATURES,
    "threshold": float(threshold),
    "score_min": float(all_scores.min()),
    "score_max": float(all_scores.max()),
    "package_score_weights": {
        "mean_score": 0.6,
        "top_mean": 0.4
    }
}
with open(f"{ARTIFACT_DIR}/runtime_config.json", "w") as f:
    json.dump(runtime_config, f, indent=2)

print("\nARTIFACTS SAVED")
print(f"Model saved to: {ARTIFACT_DIR}/isolation_forest.joblib")
print(f"Scaler saved to: {ARTIFACT_DIR}/scaler.joblib")
print(f"Config saved to: {ARTIFACT_DIR}/runtime_config.json")