import json
from data_collection.npm_client import fetch_package_metadata
from feature_engineering.timeline_features import build_timeline_features
from feature_engineering.maintainer_features import build_maintainer_features
from feature_engineering.merge_features_pipeline import merge_features
from models.model_service import score_rows, aggregate_package_scores, risk_label
from explainability.explainability_engine import build_explanations, is_stable
DEMO_DATASET_PATH = "test_data/timeline_attacked.json"

try:
    with open(DEMO_DATASET_PATH) as f:
        DATASET = json.load(f)
except FileNotFoundError:
    DATASET = []

PACKAGE_INDEX = {
    pkg["name"]: pkg
    for pkg in DATASET
}

def extract_dependencies(package_json):
    dependencies = {}
    dependencies.update(package_json.get("dependencies", {}))
    dependencies.update(package_json.get("devDependencies", {}))
    return dependencies

def load_package_data(pkg_name):
    if pkg_name in PACKAGE_INDEX:
        return PACKAGE_INDEX[pkg_name], "demo_synthetic_dataset"
    meta = fetch_package_metadata(pkg_name)
    if not meta:
        return None, "npm_fetch_failed"
    return meta, "npm_registry"


def analyze_single_package(pkg_name, version_range):
    pkg_data, source = load_package_data(pkg_name)
    if not pkg_data:
        return {
            "package": pkg_name,
            "requested_version": version_range,
            "score": None,
            "risk": "Unknown",
            "reasons": ["Package metadata could not be fetched"]
        }

    versions = pkg_data.get("versions", [])

    if not versions:
        return {
            "package": pkg_name,
            "requested_version": version_range,
            "score": None,
            "risk": "Unknown",
            "reasons": ["No version history found"]
        }

    versions = sorted(
        versions,
        key=lambda x: x.get("publish_time", "")
    )

    stable_versions = [
        v for v in versions
        if is_stable(v.get("version", ""))
    ]

    if len(stable_versions) < 2:
        return {
            "package": pkg_name,
            "requested_version": version_range,
            "score": None,
            "risk": "Unknown",
            "reasons": ["Not enough stable versions to analyze"]
        }

    timeline_features = build_timeline_features(stable_versions)
    maintainer_features = build_maintainer_features(stable_versions)

    rows = merge_features(
        pkg_name,
        stable_versions,
        timeline_features,
        maintainer_features
    )

    if not rows:
        return {
            "package": pkg_name,
            "requested_version": version_range,
            "score": None,
            "risk": "Unknown",
            "reasons": ["Feature generation failed"]
        }

    scores = score_rows(rows)
    package_scores = aggregate_package_scores(rows, scores)
    explanations = build_explanations(rows, scores)

    score = float(package_scores.get(pkg_name, 0))
    risk = risk_label(score)

    result = {
        "package": pkg_name,
        "requested_version": version_range,
        "score": round(score, 3),
        "risk": risk
    }

    if risk != "Safe":
        reasons = explanations.get(pkg_name, [])

        if not reasons:
            reasons = [
                "High anomaly score, but no single feature was strong enough to explain the decision"
            ]

        result["reasons"] = reasons

    return result


def analyze_package_json(package_json):
    if not isinstance(package_json, dict):
        return []

    dependencies = extract_dependencies(package_json)

    if not dependencies:
        return []

    results = []

    for pkg_name, version_range in dependencies.items():
        result = analyze_single_package(pkg_name, version_range)
        results.append(result)

    return sorted(
        results,
        key=lambda x: x["score"] if x["score"] is not None else -1,
        reverse=True
    )