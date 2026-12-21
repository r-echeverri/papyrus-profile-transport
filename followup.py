from pathlib import Path
import json
import sys
from bench import run


def cases(data):
    return sorted((data / "repo/benchmark/finetune_pherc0211/cases").iterdir())[:3]


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    for folder in cases(root):
        result = run(root, out, folder.name)
        print("Upstream E", result["published"]["E"])
        (out / (folder.name + ".json")).write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n"
        )
