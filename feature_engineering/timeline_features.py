from datetime import datetime, timedelta
import math
import re
import numpy as np

def to_dt(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00"))

def safe_log(x):
    return math.log1p(max(x, 0))

def safe_std(arr):
    return np.std(arr) if len(arr) > 1 else 0

def parse_version(v):
    nums = re.findall(r'\d+', v)
    nums = list(map(int, nums[:3]))
    while len(nums) < 3:
        nums.append(0)
    return nums

def build_timeline_features(versions):
    features = []
    gaps = []
    densities = []
    for i in range(len(versions)):
        v = versions[i]
        t = to_dt(v["publish_time"])
        size = v["size"]
        if i == 0:
            gap = 1
        else:
            t_prev = to_dt(versions[i-1]["publish_time"])
            gap = max((t - t_prev).total_seconds(), 1)

        gaps.append(gap)

        window = gaps[max(0, i-10):i]
        if len(window) >= 3:
            mean_gap = np.mean(window)
            std_gap = safe_std(window)
            gap_z = (gap - mean_gap) / std_gap if std_gap > 0 else 0
        else:
            mean_gap = gap
            gap_z = 0

        inactivity_flag = 1 if gap_z > 2 else 0
        if i == 0:
            size_log_diff = 0
        else:
            prev_size = versions[i-1]["size"]
            if prev_size > 0 and size > 0:
                size_log_diff = math.log(size) - math.log(prev_size)
            else:
                size_log_diff = 0

        window_24h = t - timedelta(hours=24)
        count = 0
        j = i - 1
        while j >= 0:
            prev_t = to_dt(versions[j]["publish_time"])
            if prev_t < window_24h:
                break
            count += 1
            j -= 1

        densities.append(count)
        density_window = densities[max(0, i-10):i]

        if len(density_window) >= 3:
            avg_density = np.mean(density_window)
            std_density = safe_std(density_window)

            density_z = (count - avg_density) / std_density if std_density > 0 else 0
        else:
            density_z = 0

        if len(window) >= 3 and mean_gap > 0:
            recent_rate = 1 / gap
            historical_rate = 1 / mean_gap
            acceleration = recent_rate / historical_rate
        else:
            acceleration = 1

        if len(window) >= 5:
            instability = np.std(window) / np.mean(window)
        else:
            instability = 0

        if i == 0:
            jump_flag = 0
        else:
            try:
                p = parse_version(versions[i-1]["version"])
                c = parse_version(v["version"])
                major_diff = c[0] - p[0]
                jump_flag = 1 if major_diff > 1 else 0

            except:
                jump_flag = 0

        burst_flag = 1 if density_z > 2 else 0

        features.append({
            "gap_z": gap_z,
            "inactivity_flag": inactivity_flag,
            "size_log_diff": size_log_diff,
            "density_z": density_z,
            "acceleration": acceleration,
            "instability": instability,
            "jump_flag": jump_flag,
            "burst_flag": burst_flag
        })

    return features