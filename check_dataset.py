import json
from datetime import datetime
def to_dt(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00"))

with open("dataset/valid_packages.json") as f:
    data = json.load(f)

print("\nSAMPLE PACKAGE")
print(data[0])

print("\nDATASET SIZE")
print(len(data))
counts = [len(pkg["versions"]) for pkg in data]

print("\nVERSION COUNT")
print("min:", min(counts))
print("max:", max(counts))

sizes = []

for pkg in data:
    for v in pkg["versions"]:
        sizes.append(v["size"])

print("\nSIZE CHECK")
print("min:", min(sizes))
print("max:", max(sizes))


print("\nMAINTAINER SAMPLE")
for pkg in data[:3]:
    print(pkg["versions"][0]["maintainers"])

gaps = []

for pkg in data:
    versions = pkg["versions"]

    for i in range(1, len(versions)):
        t1 = to_dt(versions[i]["publish_time"])
        t0 = to_dt(versions[i-1]["publish_time"])

        gaps.append((t1 - t0).total_seconds())

print("\nGAP CHECK")
print("min gap:", min(gaps))
print("max gap:", max(gaps))