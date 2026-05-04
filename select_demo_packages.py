import json
import random
from pipeline.analyze_pipeline import analyze_single_package

CANDIDATE_FILE = "test_data/timeline_attacked.json"
OUTPUT_FILE = "demo_package.json"

SAFE_PACKAGES = [
    "react",
    "express",
    "lodash",
    "axios",
    "moment"
]
def load_candidates():
    with open(CANDIDATE_FILE) as f:
        data = json.load(f)
    return [pkg["name"] for pkg in data]


def select_demo_results(results):
    high = [r for r in results if r["risk"] == "High Risk"]
    suspicious = [r for r in results if r["risk"] == "Suspicious"]
    safe = [
        analyze_single_package(name, "*")
        for name in SAFE_PACKAGES
    ]
    safe = [
        r for r in safe
        if r["score"] is not None and r["risk"] == "Safe"
    ]

    random.shuffle(high)
    random.shuffle(suspicious)
    random.shuffle(safe)
    selected = []
    selected += high[:2]
    selected += suspicious[:3]
    selected += safe[:]
    random.shuffle(selected)
    return selected

def main():
    package_names = load_candidates()
    results = []
    for name in package_names:
        result = analyze_single_package(name, "*")
        if result["score"] is not None:
            results.append(result)
    selected = select_demo_results(results)
    print("\nSELECTED DEMO PACKAGES")
    for r in selected:
        print("\nPackage:", r["package"])
        print("Risk:", r["risk"])
        print("Score:", r["score"])
        if r["risk"] == "Safe":
            print("Reasons: none")
        else:
            print("Reasons:")
            for reason in r.get("reasons", []):
                print("-", reason)

    package_json = {
        "name": "depshield-demo-app",
        "version": "1.0.0",
        "dependencies": {
            r["package"]: "*"
            for r in selected
        }
    }

    with open(OUTPUT_FILE, "w") as f:
        json.dump(package_json, f, indent=2)

    print(f"\nSaved demo package.json to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
