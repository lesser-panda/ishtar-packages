#!/usr/bin/env python3
"""ci/releases.py : print the Fedora releases to build for, as a JSON list of container tags.

Source: Bodhi (Fedora's update system). Every Fedora release that is supported ("current"), branched but not yet
released ("frozen"/"pending" with a branch fN) or Rawhide (branch "rawhide") is built; end-of-life releases drop out on
their own, new ones appear the day Fedora branches them. Container tag: the version number, or "rawhide".
Fails (non-zero) if Bodhi cannot be read or returns nothing usable: the workflow then builds nothing and publishes
nothing, rather than guessing.
"""
import json
import re
import sys
import urllib.request

URL = "https://bodhi.fedoraproject.org/releases/?exclude_archived=true&rows_per_page=100"


def main():
    with urllib.request.urlopen(URL, timeout=60) as r:
        data = json.load(r)
    tags = []
    for rel in data.get("releases", []):
        if rel.get("id_prefix") != "FEDORA" or not re.fullmatch(r"F\d+", rel.get("name", "")):
            continue                       # ELN, EPEL, container/flatpak streams
        if rel.get("state") not in ("current", "frozen", "pending"):
            continue
        tags.append("rawhide" if rel.get("branch") == "rawhide" else str(int(rel["version"])))
    if not tags:
        sys.exit("no active Fedora releases found in Bodhi")
    tags = sorted(set(tags), key=lambda t: (t == "rawhide", int(t) if t.isdigit() else 0))
    print(json.dumps(tags))


if __name__ == "__main__":
    main()
