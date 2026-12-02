#!/usr/bin/env python3
"""Add FCC's June 2026 fixed broadband summary as a unit-based county measure."""
import argparse
import csv
import hashlib
import io
import json
import runpy
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dist/data"
SOURCE = "https://broadbandmap.fcc.gov/data-download/nationwide-data"
MEMBER = "bdc_us_fixed_broadband_summary_by_geography_J26_24nov2026.csv"
ARCHIVE_SHA256 = "751fb313ed899eada2b128a810a97022f36d409c897895511381bbe064aaa74a"
EXTRACT_SHA256 = "036ecc32f4290218e8bb612af74d57c7d9333b80e34a80b9d31d6e07369180df"
DATASET_ID = "units-without-100-20"
NOTE = (
    "The FCC National Broadband Map counts serviceable units. This measure subtracts the reported "
    "share with residential fixed terrestrial service at 100/20 Mbps or faster from 100%. "
    "The June 2026 data use the November 24 revision. Advertised availability can vary by address. "
    "The separate June 2024 measure weights its estimates by residents."
)


def source_rows(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.suffix.lower() == ".zip":
        assert digest == ARCHIVE_SHA256, "Unexpected FCC archive checksum"
        with ZipFile(path) as archive, archive.open(MEMBER) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                if (row["area_data_type"], row["geography_type"], row["biz_res"], row["technology"]) == (
                    "Total", "County", "R", "Any Terrestrial"
                ):
                    yield row
    else:
        assert digest == EXTRACT_SHA256, "Unexpected FCC county extract checksum"
        with path.open(newline="", encoding="utf-8") as stream:
            yield from csv.DictReader(stream)


def build(path, counties):
    published = {}
    for row in source_rows(path):
        fips = row["geography_id"]
        assert len(fips) == 5 and fips.isascii() and fips.isdecimal() and fips not in published, fips
        units = int(row["total_units"])
        fraction = Decimal(row["speed_100_20"]) if row["speed_100_20"] else None
        assert units >= 0 and (fraction is None or fraction.is_finite() and 0 <= fraction <= 1), fips
        published[fips] = (units, fraction)
    assert len(published) == 3232

    records = {}
    for fips in sorted(counties):
        units, served = published.get(fips, (0, None))
        if units and served is not None:
            records[fips] = {"status": "available", "value": float((1 - served) * 100),
                             "sourceAccessPercent": float(served * 100), "serviceableUnits": units}
        else:
            records[fips] = {"status": "unavailable", "value": None,
                             "reason": "The FCC has no matching availability estimate and unit count for this area."}
    scores = [row["value"] for row in records.values() if row["status"] == "available"]
    assert sum(row["status"] == "available" and not fips.startswith("09") for fips, row in records.items()) == 3099
    citation = "Federal Communications Commission, National Broadband Map, Broadband Data Collection."
    return {
        "id": DATASET_ID, "title": "Units without reported residential 100/20 Mbps access",
        "unit": "% of serviceable units", "period": "June 2026", "release": "November 24, 2026 revision",
        "source": "FCC National Broadband Map", "sourceUrl": SOURCE, "citation": citation,
        "sourceFiles": [{"name": MEMBER + ".zip", "url": SOURCE, "sha256": ARCHIVE_SHA256}],
        "countyExtractSha256": EXTRACT_SHA256, "denominator": "serviceableUnits",
        "connecticutGap": "The FCC summary uses the former counties and supplies no matching estimates for these planning regions.",
        "direction": "higher-worse", "note": NOTE, "min": min(scores), "max": max(scores), "records": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="official FCC ZIP or verified county extract")
    parser.add_argument("--out", type=Path, default=DATA / "broadband.json")
    args = parser.parse_args()
    geography = json.loads((DATA / "counties.geojson").read_text(encoding="utf-8"))
    counties = {feature["properties"]["fips"] for feature in geography["features"]}
    payload = json.loads(args.out.read_text(encoding="utf-8"))
    assert payload["datasets"][0]["id"] == "without-100-20"
    dataset = build(args.source, counties)
    payload["datasets"] = [row for row in payload["datasets"] if row["id"] != DATASET_ID] + [dataset]
    write_atomic = runpy.run_path(str(Path(__file__).with_name("prepare-broadband.py")))["write_atomic"]
    write_atomic(args.out, payload)


if __name__ == "__main__":
    main()
