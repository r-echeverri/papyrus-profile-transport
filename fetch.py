"""Retrieve only pinned case inputs, metadata and listed local chunks."""

from pathlib import Path
import argparse
import hashlib
import json
import urllib.request


def check(root, offline=False, demo=False):
    entries = json.loads(Path(__file__).with_name("manifest.json").read_text())
    if demo:
        wanted = [
            ".zarray",
            "33/38/30",
            "33/38/31",
            "33/38/32",
            "33/39/30",
            "33/39/31",
            "33/39/32",
            "34/38/31",
            "34/38/32",
        ]
        entries = {"ct211/0/" + i: entries["ct211/0/" + i] for i in wanted}
    for rel, info in entries.items():
        path = root / rel
        if not path.exists():
            if offline:
                raise FileNotFoundError(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            print("Fetching", rel, flush=True)
            with urllib.request.urlopen(info["url"], timeout=90) as response:
                raw = response.read(info["bytes"] + 1)
            if hashlib.sha256(raw).hexdigest() != info["sha256"]:
                raise ValueError(rel)
            with path.open("xb") as fh:
                fh.write(raw)
        if hashlib.sha256(path.read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError("Data mismatch: " + rel)
    print("Verified", len(entries), "objects")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    check(a.folder, a.offline, a.demo)
