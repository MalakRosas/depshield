import numpy as np
from collections import defaultdict


def is_stable(version):
    if not version:
        return False
    return not any(x in version.lower() for x in ["alpha", "beta", "canary", "rc"])


def get_top_versions(rows, scores, k_ratio=0.2):
    scores = np.array(scores)
    k = max(2, int(len(scores) * k_ratio))
    idx = np.argsort(scores)[-k:]
    return [rows[i] for i in idx]


def compute_package_score(scores):
    scores = np.array(scores)
    mean_score = np.mean(scores)
    top_mean = np.mean(np.sort(scores)[-max(2, int(len(scores) * 0.2)):])
    return 0.6 * mean_score + 0.4 * top_mean


def compute_normal_baseline(data):
    normal = [r for r in data if r.get("synthetic", 0) == 0]

    return {
        "churn": np.mean([r.get("churn_ratio", 0) for r in normal]) if normal else 0,
        "overlap": np.mean([r.get("overlap_ratio", 1) for r in normal]) if normal else 1,
        "new": np.mean([r.get("new_ratio", 0) for r in normal]) if normal else 0,
        "burst": np.mean([r.get("burst_churn_flag", 0) for r in normal]) if normal else 0,
        "gap": np.mean([min(max(r.get("gap_z", 0), -5), 5) for r in normal]) if normal else 0,
        "size": np.mean([min(max(r.get("size_log_diff", 0), -3), 3) for r in normal]) if normal else 0,
    }


def get_time_gap_days(current, previous):
    try:
        return abs(
            (
                np.datetime64(current["publish_time"])
                - np.datetime64(previous["publish_time"])
            )
            .astype("timedelta64[D]")
            .astype(int)
        )
    except Exception:
        return None


def evidence_value(row, key):
    val = row.get(key, 0)

    if key == "overlap_ratio":
        return 1 - val

    if key in ["gap_z", "density_z", "size_log_diff", "churn_ratio", "new_ratio", "churn_spike"]:
        return max(val, 0)

    if key == "burst_churn_flag":
        return val

    return abs(val)


def is_valid_evidence(curr, prev, reason_name):
    gap = get_time_gap_days(curr, prev)

    if reason_name == "Irregular release timing":
        return gap is not None and gap >= 2

    if reason_name == "Frequent release bursts":
        return gap is not None and gap <= 1

    return True


def format_evidence(prev, curr, reason_name):
    base = f"{prev.get('version', '?')} → {curr.get('version', '?')}"
    gap = get_time_gap_days(curr, prev)

    if reason_name == "Frequent release bursts":
        if gap == 0:
            return f"{base}, multiple releases on the same day"
        if gap == 1:
            return f"{base}, releases within 1 day"

    if reason_name == "Irregular release timing":
        if gap is not None:
            return f"{base}, {gap} days between releases"

    return base


def get_evidence(rows, key, reason_name, top_n=2):
    rows = sorted(rows, key=lambda r: r.get("publish_time", ""))

    scored = []

    for i in range(1, len(rows)):
        curr = rows[i]
        prev = rows[i - 1]

        if not is_valid_evidence(curr, prev, reason_name):
            continue

        val = evidence_value(curr, key)

        if val <= 0:
            continue

        scored.append((val, curr, prev))

    scored = sorted(scored, key=lambda x: x[0], reverse=True)

    return [
        format_evidence(prev, curr, reason_name)
        for val, curr, prev in scored[:top_n]
    ]


def extract_reasons(rows, baseline, package_score):
    if not rows:
        return []

    avg = {
        "churn": np.mean([r.get("churn_ratio", 0) for r in rows]),
        "overlap": np.mean([r.get("overlap_ratio", 1) for r in rows]),
        "new": np.mean([r.get("new_ratio", 0) for r in rows]),
        "burst": np.mean([r.get("burst_churn_flag", 0) for r in rows]),
        "gap": np.mean([min(max(r.get("gap_z", 0), -5), 5) for r in rows]),
        "size": np.mean([min(max(r.get("size_log_diff", 0), -3), 3) for r in rows]),
    }

    signals = {
        "High maintainer churn": (
            avg["churn"] - baseline["churn"],
            "churn_ratio",
            "maintainer",
        ),
        "Low maintainer overlap": (
            (baseline["overlap"] - avg["overlap"]) * 0.6,
            "overlap_ratio",
            "maintainer",
        ),
        "New maintainer identity appeared": (
            (avg["new"] - baseline["new"]) * 0.7,
            "new_ratio",
            "maintainer",
        ),
        "Frequent release bursts": (
            (avg["burst"] - baseline["burst"]) * 1.1,
            "burst_churn_flag",
            "timeline",
        ),
        "Irregular release timing": (
            (abs(avg["gap"]) - abs(baseline["gap"])) * 1.2,
            "gap_z",
            "timeline",
        ),
        "Sudden package size increase": (
            (avg["size"] - baseline["size"]) * 1.2,
            "size_log_diff",
            "size",
        ),
    }

    signals = {
        name: (score, feature_key, reason_type)
        for name, (score, feature_key, reason_type) in signals.items()
        if score > 0.25
    }

    if "New maintainer identity appeared" in signals:
        if signals["New maintainer identity appeared"][0] < 0.30:
            del signals["New maintainer identity appeared"]

    if not signals:
        return []

    sorted_signals = sorted(signals.items(), key=lambda x: -x[1][0])

    reasons = []
    used_types = set()

    for name, (raw_score, feature_key, reason_type) in sorted_signals:
        if len(reasons) == 3:
            break

        if reason_type in used_types:
            continue

        evidence = get_evidence(rows, feature_key, name)

        if not evidence:
            continue

        used_types.add(reason_type)

        raw_score = min(raw_score, 1.0)

        if raw_score > 0.75:
            level = "High"
        elif raw_score > 0.40:
            level = "Medium"
        else:
            level = "Low"

        reasons.append(
            f"{name} ({level}) → evidence: {', '.join(evidence)}"
        )

    return reasons


def build_explanations(data, final_scores):
    package_rows = defaultdict(list)
    package_scores = defaultdict(list)

    for row, score in zip(data, final_scores):
        if not is_stable(row.get("version", "")):
            continue

        pkg = row["package"]
        package_rows[pkg].append(row)
        package_scores[pkg].append(score)

    stable_data = [
        row for row in data
        if is_stable(row.get("version", ""))
    ]

    baseline = compute_normal_baseline(stable_data)

    explanations = {}

    for pkg in package_rows:
        rows = package_rows[pkg]
        scores = package_scores[pkg]

        top_rows = get_top_versions(rows, scores)

        explanations[pkg] = extract_reasons(
            top_rows,
            baseline,
            compute_package_score(scores)
        )

    return explanations