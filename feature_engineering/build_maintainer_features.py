import json
from feature_engineering.maintainer_features import build_maintainer_features

def process_maintainers(input_file, output_file):
    with open(input_file) as f:
        data = json.load(f)
    rows = []
    for pkg in data:
        name = pkg["name"]
        # ensure chronological order
        versions = sorted(pkg["versions"], key=lambda x: x.get("publish_time", ""))
        features = build_maintainer_features(versions)
        if len(features) != len(versions):
            continue
        for i in range(len(versions)):
            ftr = features[i]
            v = versions[i]
            rows.append({
                "package": name,
                "version": v["version"],
                "publish_time": v.get("publish_time") or "",
                "churn_ratio": ftr.get("churn_ratio", 0),
                "removal_ratio": ftr.get("removal_ratio", 0),
                "overlap_ratio": ftr.get("overlap_ratio", 1),
                "maint_gap_z": ftr.get("maint_gap_z", 0),
                "maint_inactivity": ftr.get("maint_inactivity", 0),
                "full_replacement": ftr.get("full_replacement", 0),
                "new_ratio": ftr.get("new_ratio", 0),
                "churn_spike": ftr.get("churn_spike", 1),
                "churn_instability": ftr.get("churn_instability", 0),
                "burst_churn_flag": ftr.get("burst_churn_flag", 0),
                "synthetic": v.get("synthetic", 0)
            })

    print("Maintainer rows:", len(rows))
    normal = sum(1 for r in rows if r["synthetic"] == 0)
    mal = sum(1 for r in rows if r["synthetic"] == 1)
    print("Normal rows:", normal)
    print("Malicious rows:", mal)

    with open(output_file, "w") as f:
        json.dump(rows, f, indent=2)

if __name__ == "__main__":
    process_maintainers(
        "test_data/timeline_attacked.json",
        "test_data/maintainer_features.json"
    )