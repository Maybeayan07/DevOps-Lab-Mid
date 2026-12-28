"""Check Flask and SQLite. Use --home to also fetch the deployed form from Jenkins."""
import json
import os
import sys
from urllib.request import ProxyHandler, build_opener

base = "http://127.0.0.1:" + os.environ.get("PORT", "5000")
http = build_opener(ProxyHandler({}))


def get(path):
    with http.open(base + path, timeout=3) as response:
        if response.status != 200:
            raise SystemExit(f"GET {path} failed with HTTP {response.status}")
        result = response.read()
    print(f"GET {path} HTTP 200")
    return result


if __name__ == "__main__":
    if json.loads(get("/health")).get("status") != "ok":
        raise SystemExit("Storage check failed")
    if "--home" in sys.argv:
        if b"Assignment Submission Portal" not in get("/"):
            raise SystemExit("Unexpected portal page")
        print("Portal form and database are ready.")
