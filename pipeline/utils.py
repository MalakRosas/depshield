def extract_packages(package_json):

    deps = package_json.get("dependencies", {})
    dev = package_json.get("devDependencies", {})

    return list(set(list(deps.keys()) + list(dev.keys())))