"""Load sample data into the runtime JSON data store."""

import json
import shutil
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent / "data" / "samples"
STORE_DIR = Path(__file__).resolve().parent / "data" / "store"


def load_sample_data(force: bool = False) -> None:
    """Copy sample data files to the store directory.

    Args:
        force: If True, overwrite existing store files.
    """
    STORE_DIR.mkdir(parents=True, exist_ok=True)

    files = ["leads.json", "properties.json", "agents.json", "showings.json", "follow_ups.json"]
    for filename in files:
        src = SAMPLES_DIR / filename
        dst = STORE_DIR / filename
        if not src.exists():
            print(f"  Warning: sample file {filename} not found")
            continue
        if dst.exists() and not force:
            print(f"  Skipped {filename} (already exists, use force=True to overwrite)")
            continue
        shutil.copy2(src, dst)
        # Count records
        with open(dst, "r") as f:
            data = json.load(f)
        print(f"  Loaded {filename}: {len(data)} records")

    print(f"\nData store ready at: {STORE_DIR}")


if __name__ == "__main__":
    import sys
    force = "--force" in sys.argv
    print("Loading sample data into store...")
    load_sample_data(force=force)
