import json
import random
from data_collection.npm_client import fetch_package_metadata
from data_collection.package_filter import validate_package

def build_valid_dataset(input_file, output_file):
    with open(input_file) as f:
        packages = json.load(f)
    final = []
    for name in packages:
        print("Checking:", name)
        meta = fetch_package_metadata(name)
        if not meta:
            continue
        
        if not validate_package(meta):
            continue
        final.append(meta)

    print("Final dataset:", len(final))

    random.shuffle(final)
    final = final[:300]

    with open(output_file, "w") as f:
        json.dump(final, f, indent=2)

if __name__ == "__main__":
    build_valid_dataset(
        "dataset/packages_dataset.json",
        "dataset/valid_packages.json"
    )