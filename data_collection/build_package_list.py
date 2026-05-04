import string
import time 
import random 
import json
from data_collection.search_packages import search_packages

def build_package_list(target_size=800):
    keywords = [
        "react", "util", "api", "test", "core",
        "data", "cli", "build", "tool", "js",
        "node", "express", "config", "parser",
        "file", "http", "auth", "crypto",
        "cache", "stream", "logger",
        "random", "legacy", "deprecated", "old",
        "beta", "temp", "example", "sample"
    ]
    keywords.extend(random.sample(string.ascii_lowercase, 10))
    random.shuffle(keywords)
    all_packages = []
    for k in keywords:
        print(f"Searching: {k}")
        results = []
        offsets = random.sample([0, 50, 100, 150, 200], 3)

        for offset in offsets:
            batch = search_packages(k, size=50, offset=offset)
            if batch:
                results.extend(batch)
            time.sleep(0.5)
        all_packages.extend(results)
    unique_packages = list(set(all_packages))
    random.shuffle(unique_packages)
    return unique_packages[:target_size]


if __name__ == "__main__":
    packages = build_package_list(800)
    print("Final packages:", len(packages))
    with open("dataset/packages_dataset.json", "w") as f:
        json.dump(packages, f, indent=2)