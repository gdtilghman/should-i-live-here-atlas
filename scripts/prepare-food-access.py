#!/usr/bin/env python3
"""Prepare county food access from the USDA ERS July 2026 SNAP retailer archive."""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dist/data"
SOURCE = "https://www.ers.usda.gov/data-products/food-access-research-atlas/download-the-data"
ARCHIVE = "https://www.ers.usda.gov/media/29395/2025-snap-authorized-retailer-access-map-sram-data.zip"
SHA256 = "8e8ccda55aa478dd5907050249c28157d445568d242db8b5f85231b82c8afdbf"
DATASET_ID = "without-vehicle-over-one-road-mile"
NOTE = (
    "Estimated share of occupied homes that lack a vehicle and are more than one road mile from the "
    "nearest retailer authorized to accept SNAP. The USDA model combines June 2025 retailer locations, "
    "2020–2024 ACS vehicle estimates and 2020 Census occupied housing units. The distance follows roads. "
    "The measure describes access to SNAP retailers and does not measure food prices or whether households receive SNAP."
)


def read_tracts(archive, member, columns):
    result = {}
    with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="cp1252") as stream:
        for row in csv.DictReader(stream):
            fips = row["CensusTract20"].zfill(11)
            assert len(fips) == 11 and fips.isascii() and fips.isdecimal() and fips not in result, fips
            result[fips] = tuple(row[column] for column in columns)
    return result


def build(path, counties, *, ct_regions=None):
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == SHA256, "Unexpected USDA source checksum"
    with ZipFile(path) as archive:
        homes = read_tracts(archive, "SRAM General Tract Characteristics Data.csv", ["OHU2020", "County24"])
        driving = read_tracts(archive, "SRAM Driving Distance Data.csv",
                              ["DD_SRAM_lahunv1", "DD_SRAM_lahunv1share", "County24"])
    assert homes.keys() == driving.keys() and len(homes) == 84119
    totals = defaultdict(Counter)
    for tract, (raw_count, raw_share, region_name) in driving.items():
        fips = tract[:5]
        # The tract ID encodes the former county. USDA supplies the current
        # planning region separately in both tables, so no area weights are needed.
        if ct_regions is not None and fips.startswith("09"):
            assert homes[tract][1] == region_name and region_name in ct_regions, tract
            fips = ct_regions[region_name]
        if fips not in counties:
            continue
        occupied = int(homes[tract][0])
        assert occupied >= 0, tract
        county = totals[fips]
        county["occupied"] += occupied
        if not raw_count or not raw_share:
            county["missing"] += occupied > 0
            continue
        count, share = float(raw_count), float(raw_share)
        if not (0 <= count <= occupied and 0 <= share <= 100):
            county["inconsistent"] += 1
            continue
        assert count.is_integer(), (tract, count)
        if occupied:
            assert math.isclose(count / occupied * 100, share, rel_tol=0, abs_tol=0.005001), tract
        county["estimated"] += int(count)

    records = {}
    for fips in sorted(counties):
        row = totals.get(fips)
        if not row or not row["occupied"]:
            reason = "The USDA release has no matching occupied housing units for this area."
        elif row["inconsistent"]:
            reason = "For at least one tract, the USDA estimate exceeds the number of occupied housing units."
        elif row["missing"]:
            reason = "The USDA estimate is missing for at least one occupied tract in this area."
        else:
            records[fips] = {
                "value": round(row["estimated"] / row["occupied"] * 100, 6),
                "status": "available", "occupiedHousingUnits": row["occupied"],
                "estimatedLowAccessHousingUnits": row["estimated"],
            }
            continue
        records[fips] = {"value": None, "status": "unavailable", "reason": reason}
    scores = [row["value"] for row in records.values() if row["status"] == "available"]
    if ct_regions is not None:
        assert set(totals) == set(counties) == set(ct_regions.values())
        assert len(scores) == 9
        return {DATASET_ID: records}
    assert len(scores) == 3100 and sum(row["inconsistent"] for row in totals.values()) == 6
    assert sum(row["missing"] for row in totals.values()) == 14
    citation = "USDA Economic Research Service, Food Access Research Atlas, SNAP-authorized Retailer Access Map."
    dataset = {
        "id": DATASET_ID, "title": "Homes without a vehicle and over one road mile from a SNAP retailer",
        "unit": "% of occupied housing units", "period": "June 2025 retailer locations",
        "release": "July 2026", "source": "USDA ERS Food Access Research Atlas",
        "sourceUrl": SOURCE, "sourceFiles": [{"url": ARCHIVE, "sha256": SHA256}], "citation": citation,
        "note": NOTE, "direction": "higher-worse", "min": min(scores), "max": max(scores), "records": records,
    }
    return {"sourceUrl": SOURCE, "datasets": [dataset]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="USDA ZIP archive")
    parser.add_argument("--out", type=Path, default=DATA / "food.json")
    args = parser.parse_args()
    geography = json.loads((DATA / "counties.geojson").read_text(encoding="utf-8"))
    counties = {feature["properties"]["fips"] for feature in geography["features"]}
    payload = build(args.source, counties)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
