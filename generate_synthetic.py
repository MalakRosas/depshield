import json
import random
import copy
from datetime import datetime, timedelta

INPUT = "dataset/valid_packages.json"
OUTPUT = "test_data/timeline_attacked.json"
random.seed(42)

def parse_time(t):
    return datetime.fromisoformat(t.replace("Z", "+00:00"))

def format_time(t):
    return t.isoformat().replace("+00:00", "Z")

def select_attack_indices(versions):
    n = len(versions)
    if n <= 3:
        return {n - 1}
    k = random.randint(3, min(6, n - 1))
    mode = random.choice(["end", "burst"])
    if mode == "end":
        start = max(1, n - k)
        return set(range(start, n))
    start = random.randint(1, max(1, n - k))
    return set(range(start, start + k))

def select_attack_type():
    return random.choices(
        ["takeover", "release", "hybrid"],
        weights=[0.15, 0.15, 0.70],
        k=1
    )[0]

def make_attacker():
    attacker_id = random.randint(1000, 9999)
    return {
        "name": f"unknown_user_{attacker_id}",
        "email": f"attacker_{attacker_id}@mail.com"
    }

def inject_attack(versions):
    versions = sorted(versions, key=lambda x: x["publish_time"])
    attacked = []
    attack_indices = select_attack_indices(versions)
    attack_type = select_attack_type()
    prev_time = None
    burst_start_time = None
    attack_order = 0

    for i, v in enumerate(versions):
        row = copy.deepcopy(v)
        current_time = parse_time(v["publish_time"])
        if i not in attack_indices:
            row["synthetic"] = 0
            prev_time = current_time
            attacked.append(row)
            continue
        row["synthetic"] = 1

        # TIME ATTACK
        if attack_type in ["release", "hybrid"]:
            if burst_start_time is None:
                if prev_time:
                    burst_start_time = prev_time + timedelta(hours=1)
                else:
                    burst_start_time = current_time
            current_time = burst_start_time + timedelta(hours=attack_order * 2)
            row["publish_time"] = format_time(current_time)

        # MAINTAINER ATTACK
        if attack_type in ["takeover", "hybrid"]:
            attacker = make_attacker()
            row["maintainers"] = [attacker]

        # SIZE ATTACK
        if attack_type in ["release", "hybrid"]:
            base_size = row.get("size", 1000)
            if base_size <= 0:
                base_size = 1000
            row["size"] = int(base_size * random.uniform(5.0, 15.0))
        attack_order += 1
        prev_time = current_time
        attacked.append(row)
    return sorted(attacked, key=lambda x: x["publish_time"])

def generate():
    with open(INPUT) as f:
        packages = json.load(f)
    new_packages = []
    target_ratio = 0.3
    target_count = int(len(packages) * target_ratio)
    selected_idx = set(
        random.sample(range(len(packages)), target_count)
    )
    for i, pkg in enumerate(packages):
        pkg_copy = copy.deepcopy(pkg)
        if i in selected_idx:
            pkg_copy["versions"] = inject_attack(pkg_copy["versions"])
        else:
            for v in pkg_copy["versions"]:
                v["synthetic"] = 0

        new_packages.append(pkg_copy)

    with open(OUTPUT, "w") as f:
        json.dump(new_packages, f, indent=2)

    print("Done: stronger timeline attacks generated")
    print("Attacked packages:", target_count)
    print("Total packages:", len(packages))
    print("Ratio:", round(target_count / len(packages), 3))


if __name__ == "__main__":
    generate()