def merge_features(pkg, versions, timeline, maintainer):

    rows = []

    if not (len(versions) == len(timeline) == len(maintainer)):
        return []

    for i in range(len(versions)):

        t = timeline[i]
        m = maintainer[i]
        v = versions[i]

        rows.append({
            "package": pkg,
            "version": v.get("version", ""),
            "publish_time": v.get("publish_time") or "",
            "gap_z": t.get("gap_z", 0),
            "size_log_diff": t.get("size_log_diff", 0),
            "density_z": t.get("density_z", 0),
            "acceleration": t.get("acceleration", 0),
            "instability": t.get("instability", 0),
            "churn_ratio": m.get("churn_ratio", 0),
            "overlap_ratio": m.get("overlap_ratio", 1),
            "new_ratio": m.get("new_ratio", 0),
            "churn_spike": m.get("churn_spike", 0),
            "burst_churn_flag": m.get("burst_churn_flag", 0),
            "synthetic": 0
        })

    return rows
