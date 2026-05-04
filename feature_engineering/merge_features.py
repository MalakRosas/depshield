import json

def merge_features(timeline_file, maintainer_file, output_file):
    with open(timeline_file) as f:
        timeline = json.load(f)
    with open(maintainer_file) as f:
        maint = json.load(f)
    # consistent sorting
    timeline = sorted(timeline, key=lambda x: (x["package"], x["publish_time"]))
    maint = sorted(maint, key=lambda x: (x["package"], x["publish_time"]))

    def make_key(row):
        return (row["package"], row["publish_time"])

    maint_map = {
        make_key(row): row
        for row in maint
    }

    merged = []
    missing_count = 0

    for row in timeline:
        key = make_key(row)
        m = maint_map.get(key)
        if m is None:
            missing_flag = 1
            missing_count += 1
            m = {
                "churn_ratio": 0,
                "removal_ratio": 0,
                "overlap_ratio": 1,
                "maint_gap_z": 0,
                "maint_inactivity": 0,
                "full_replacement": 0,
                "new_ratio": 0,
                "churn_spike": 1,
                "churn_instability": 0,
                "burst_churn_flag": 0
            }
        else:
            missing_flag = 0
        merged.append({
            "package": row["package"],
            "version": row["version"],
            "publish_time": row["publish_time"],
            "gap_z": row["gap_z"],
            "inactivity_flag": row["inactivity_flag"],
            "size_log_diff": row["size_log_diff"],
            "density_z": row["density_z"],
            "acceleration": row["acceleration"],
            "instability": row["instability"],
            "jump_flag": row["jump_flag"],
            "burst_flag": row["burst_flag"],
            "churn_ratio": m["churn_ratio"],
            "removal_ratio": m["removal_ratio"],
            "overlap_ratio": m["overlap_ratio"],
            "maint_gap_z": m["maint_gap_z"],
            "maint_inactivity": m["maint_inactivity"],
            "full_replacement": m["full_replacement"],
            "new_ratio": m["new_ratio"],
            "churn_spike": m["churn_spike"],
            "churn_instability": m["churn_instability"],
            "burst_churn_flag": m["burst_churn_flag"],
            "maintainer_missing": missing_flag,
            "synthetic": row["synthetic"]
        })

    print("Merged rows:", len(merged))
    print("Missing maintainer rows:", missing_count)
    print("Missing ratio:", round(missing_count / len(timeline), 4))

    with open(output_file, "w") as f:
        json.dump(merged, f, indent=2)


if __name__ == "__main__":
    merge_features(
        "test_data/timeline_features.json",
        "test_data/maintainer_features.json",
        "test_data/final_features.json"
    )