from datetime import datetime
def validate_package(pkg):
    versions = pkg.get("versions", [])

    if len(versions) < 3:
        return False
    valid = 0
    for v in versions:
        if v.get("publish_time"):
            valid += 1
    if valid < 3:
        return False

    return True