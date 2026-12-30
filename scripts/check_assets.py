#!/usr/bin/env python3
"""Verify the pinned resource bytes in the source tree and optional pack output."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod"
SOURCE = "https://github.com/Mrbysco/Measurements/blob/72406856f7e26e83e38f220def86a7d3a69246b0/"


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(message)


def verify(packed: Path | None) -> None:
    with (ROOT / "SOURCE.tsv").open(encoding="utf-8", newline="") as pins:
        rows = list(csv.DictReader(pins, delimiter="\t"))
    files = {r["filename"] for r in rows}
    actual = {
        file.relative_to(MOD).as_posix()
        for directory in ("assets", "data")
        for file in (MOD / directory).rglob("*")
        if file.is_file()
    }
    require(files == actual | {"LICENSE-UPSTREAM"}, "Unexpected or unpinned resources")
    require(len(rows) == len(files) == 8, "Expected seven resources and one notice")
    for row in rows:
        name = row["filename"]
        require(row["project"] == "478559" and row["file"] == "7819739", name)
        require(row["source"].startswith(SOURCE), f"Missing source pin for {name}")
        data = (MOD / name).read_bytes()
        blob = b"blob %d\0" % len(data) + data
        require(hashlib.sha256(data).hexdigest() == row["sha256"], f"SHA-256 mismatch for {name}")
        require(hashlib.sha1(blob).hexdigest() == row["git_blob"], f"Git object mismatch for {name}")
        if name.endswith(".json"):
            json.loads(data)

    if packed:
        with zipfile.ZipFile(packed / "measurements-0.1.0.marrow") as code:
            for name in ("LICENSE", "LICENSE-UPSTREAM"):
                require(code.read(name) == (MOD / name).read_bytes(), f"Missing notice in pack for {name}")
            require("content.mcnt" in code.namelist(), "Missing exported item table")
        archives = list(packed.glob("measurements-assets-*.zip"))
        require(len(archives) == 1, "Expected exactly one resource archive")
        with zipfile.ZipFile(archives[0]) as resources:
            require(set(resources.namelist()) == actual, "Unexpected packed resources")
            for name in actual:
                require(resources.read(name) == (MOD / name).read_bytes(), f"Packed bytes differ for {name}")
    print("Verified seven resources and the original MIT notice")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack_directory", type=Path, nargs="?")
    verify(parser.parse_args().pack_directory)
