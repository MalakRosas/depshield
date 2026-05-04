import requests
import time
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0"
}
def fetch_package_metadata(package_name):
    url = f"https://registry.npmjs.org/{package_name}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        if r.status_code == 429:
            print("Rate limited, sleeping...")
            time.sleep(2)
            return None
        if r.status_code != 200:
            return None
        data = r.json()

        versions_dict = data.get("versions", {})
        times = data.get("time", {})
        # validation
        if not versions_dict or not times:
            return None

        versions_list = []
        last_valid_size = None 
        for version, meta in versions_dict.items():
            publish_time = times.get(version)
            if not publish_time:
                continue
            
            size = meta.get("dist", {}).get("unpackedSize")
            if not size:
                size = meta.get("dist", {}).get("size")

            if size and size > 0:
                last_valid_size = size
            else:
                size = last_valid_size if last_valid_size else 1000

            # maintainers
            maintainers = meta.get(
                "maintainers",
                data.get("maintainers", [])
            )

            versions_list.append({
                "version": version,
                "publish_time": publish_time,
                "size": size,
                "maintainers": maintainers
            })

        versions_list.sort(key=lambda x: x["publish_time"])

        MAX_VERSIONS = 200
        if len(versions_list) > MAX_VERSIONS:
            versions_list = versions_list[-MAX_VERSIONS:]

        if len(versions_list) < 3:
            return None

        return {
            "name": package_name,
            "versions": versions_list
        }

    except Exception as e:
        print("Error fetching:", package_name, "|", e)
        return None