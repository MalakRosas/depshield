import json
from feature_engineering.timeline_features import build_timeline_features

def process_timeline(input_file, output_file):
    with open(input_file) as f:
        data = json.load(f)
    rows = []
    for pkg in data:
        name = pkg["name"]
        # ensure chronological order
        versions = sorted(pkg["versions"], key=lambda x: x.get("publish_time", ""))
        features = build_timeline_features(versions)

        if len(features) != len(versions):
            continue

        for i in range(len(versions)):
            ftr = features[i]
            v = versions[i]
            rows.append({
                "package": name,
                "version": v["version"],
                "publish_time": v.get("publish_time", ""),
                "gap_z": ftr.get("gap_z", 0),
                "inactivity_flag": ftr.get("inactivity_flag", 0),
                "size_log_diff": ftr.get("size_log_diff", 0),
                "density_z": ftr.get("density_z", 0),
                "acceleration": ftr.get("acceleration", 1),
                "instability": ftr.get("instability", 0),
                "jump_flag": ftr.get("jump_flag", 0),
                "burst_flag": ftr.get("burst_flag", 0),
                "synthetic": v.get("synthetic", 0)
            })

    print("Total rows:", len(rows))
    print("Synthetic rows:", sum(r["synthetic"] for r in rows))

    with open(output_file, "w") as f:
        json.dump(rows, f, indent=2)


if __name__ == "__main__":
    process_timeline(
        "test_data/timeline_attacked.json",
        "test_data/timeline_features.json"
    )