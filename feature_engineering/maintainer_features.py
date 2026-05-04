from datetime import datetime
import numpy as np

def to_dt(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00"))

def get_identity(m):
    name = (m.get("name") or "").strip().lower()
    email = (m.get("email") or "").strip().lower()
    if not email:
        return None
    return (name, email)

def safe_std(arr):
    return np.std(arr) if len(arr) > 1 else 0

def build_maintainer_features(versions):
    features = []
    gaps = []
    churn_history = []
    for i in range(len(versions)):
        curr_m = set(
            get_identity(m)
            for m in versions[i].get("maintainers", [])
            if m and get_identity(m)
        )
        if i == 0:
            prev_m = curr_m
            gap = 1
            churn_ratio = 0
            removal_ratio = 0
            overlap = 1
            new_ratio = 0
        else:
            prev_m = set(
                get_identity(m)
                for m in versions[i-1].get("maintainers", [])
                if m and get_identity(m)
            )
            t1 = to_dt(versions[i]["publish_time"])
            t0 = to_dt(versions[i-1]["publish_time"])
            gap = max((t1 - t0).total_seconds(), 1)
            added = curr_m - prev_m
            removed = prev_m - curr_m
            union_size = len(curr_m | prev_m) or 1
            churn_ratio = len(added) / union_size
            removal_ratio = len(removed) / union_size

            overlap = len(curr_m & prev_m) / union_size

            new_ratio = len(added) / (len(curr_m) or 1)

        gaps.append(gap)
        window = gaps[max(0, i-10):i]
        if len(window) >= 3:
            mean_gap = np.mean(window)
            std_gap = safe_std(window)
            gap_z = (gap - mean_gap) / std_gap if std_gap > 0 else 0
        else:
            gap_z = 0

        maint_inactivity = 1 if gap_z > 2 else 0

        churn_history.append(churn_ratio)
        churn_window = churn_history[max(0, i-5):i]

        if len(churn_window) >= 3:
            avg_churn = np.mean(churn_window)
            std_churn = safe_std(churn_window)
            churn_spike = churn_ratio / (avg_churn + 1e-6)
            churn_instability = std_churn
        else:
            churn_spike = 1
            churn_instability = 0

        full_replacement = 1 if (overlap < 0.2 and len(curr_m) >= 2) else 0

        burst_churn_flag = 1 if churn_spike > 2 else 0

        features.append({
            "churn_ratio": churn_ratio,
            "removal_ratio": removal_ratio,
            "overlap_ratio": overlap,
            "maint_gap_z": gap_z,
            "maint_inactivity": maint_inactivity,
            "full_replacement": full_replacement,
            "new_ratio": new_ratio,
            "churn_spike": churn_spike,
            "churn_instability": churn_instability,
            "burst_churn_flag": burst_churn_flag
        })

    return features