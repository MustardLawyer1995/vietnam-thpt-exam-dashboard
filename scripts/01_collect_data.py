"""Step 01 - Download the raw exam-score files into data/raw/.

Source: https://github.com/sdgedfegw/du-lieu-diem-thi (MIT License). The CSVs are stored
with Git LFS, so for each file this script first reads the small LFS pointer (which holds
the SHA-256 and size of the real file), then downloads the real file and checks both.
A file that is already present with the right hash is skipped.

The raw files contain candidate numbers (SBD), so data/raw/*.csv is git-ignored and never
published. Only the aggregates written by steps 03 to 05 leave this folder.

Run from the project root:  python scripts/01_collect_data.py [--years 2024-2026]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CHUNK = 1 << 20


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def read_pointer(name: str) -> dict:
    url = C.POINTER_URL.format(repo=C.SOURCE_REPO, branch=C.SOURCE_BRANCH, name=name)
    text = requests.get(url, timeout=30).text
    fields = dict(line.split(" ", 1) for line in text.strip().splitlines() if " " in line)
    if "oid" not in fields:  # not an LFS pointer: the file is stored directly
        return {"sha256": None, "size": None}
    return {"sha256": fields["oid"].removeprefix("sha256:"), "size": int(fields["size"])}


def download(name: str, dest: Path) -> None:
    url = C.MEDIA_URL.format(repo=C.SOURCE_REPO, branch=C.SOURCE_BRANCH, name=name)
    tmp = dest.with_suffix(".part")
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        done, start = 0, time.time()
        with open(tmp, "wb") as f:
            for block in r.iter_content(CHUNK):
                f.write(block)
                done += len(block)
                print(f"\r   {done / 1e6:7.1f} MB  ({done / 1e6 / max(time.time() - start, 1e-3):5.1f} MB/s)",
                      end="", flush=True)
    print()
    tmp.replace(dest)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", default=C.DEFAULT_YEARS)
    ap.add_argument("--out", type=Path, default=C.RAW_DIR)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    records, failed = [], 0
    for year in sorted(C.parse_years(args.years)):
        name = C.SOURCE_FILES.get(year)
        if not name:
            print(f"{year}: no source file configured in config.SOURCE_FILES")
            failed += 1
            continue
        dest = args.out / name
        pointer = read_pointer(name)
        if dest.exists() and pointer["sha256"] and sha256(dest) == pointer["sha256"]:
            print(f"{year}: {name} already present, hash OK")
        else:
            print(f"{year}: downloading {name}")
            download(name, dest)
        digest = sha256(dest)
        ok = pointer["sha256"] in (None, digest) and pointer["size"] in (None, dest.stat().st_size)
        print(f"   sha256 {digest[:16]}... {'OK' if ok else 'MISMATCH'}")
        failed += not ok
        records.append({"year": year, "file": name, "bytes": dest.stat().st_size,
                        "sha256": digest, "hash_matches_source": ok})

    meta = {
        "source": f"https://github.com/{C.SOURCE_REPO}",
        "license": C.SOURCE_LICENSE,
        "branch": C.SOURCE_BRANCH,
        "downloaded_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": records,
    }
    (args.out / "collection_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Wrote {args.out / 'collection_metadata.json'}")
    print("Next: python scripts/02_inspect_raw.py")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
