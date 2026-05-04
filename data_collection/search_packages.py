import requests
import time
import random

HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0"
}

def search_packages(keyword, size=50, offset=0):
    url = "https://registry.npmjs.org/-/v1/search"
    params = {
        "text": keyword,
        "size": size,
        "from": offset
    }
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if r.status_code == 429:
            time.sleep(2)
            return []
        if r.status_code != 200:
            return []
        data = r.json()
        results = []

        for obj in data.get("objects", []):
            pkg = obj.get("package", {})
            name = pkg.get("name")
            if name and len(name) > 2:
                score = obj.get("score", {}).get("final", 0)
                results.append({
                    "name": name,
                    "score": score
                })

        # reduce popularity bias
        filtered = [r for r in results if r["score"] < 0.8]

        if not filtered:
            filtered = results

        names = [r["name"] for r in filtered]

        names = list(set(names))
        random.shuffle(names)
        print(f"{keyword} (offset {offset}): {len(names)}")
        time.sleep(0.5)
        return names

    except:
        return []