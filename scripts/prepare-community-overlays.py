"""Build the NCES school and IMLS library point catalogs from archived downloads."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from importlib.util import module_from_spec, spec_from_file_location

ROOT = Path(__file__).resolve().parents[1]
SPEC = spec_from_file_location("prepare_overlays", ROOT / "scripts/prepare-overlays.py")
overlays = module_from_spec(SPEC)
SPEC.loader.exec_module(overlays)

SCHOOL_URL = "https://nces.ed.gov/programs/edge/data/EDGE_GEOCODE_PUBLICSCH_2425.zip"
LIBRARY_URL = "https://www.imls.gov/sites/default/files/2026-06/pls_fy2024_csv.zip"


def school_rows(archive):
    with archive.open("EDGE_GEOCODE_PUBLICSCH_2425.TXT") as raw:
        for row in csv.reader(io.TextIOWrapper(raw, encoding="cp1252"), delimiter="|"):
            if len(row) != 23 or row[-1] != "2024-2025":
                raise ValueError("Unexpected NCES EDGE school row")
            school, _, name, _, address, city, state, *_ = row
            if not school.isdigit() or len(school) != 12:
                raise ValueError(f"Invalid NCES school ID: {school}")
            yield school, name, state, row[13], row[12], "Public school", f"{address}, {city}", None


def library_rows(archive):
    with archive.open("CSV/pls_fy24_outlet_pud24i.csv") as raw:
        reader = csv.DictReader(io.TextIOWrapper(raw, encoding="cp1252"))
        for row in reader:
            outlet = row["FSCSKEY"] + "-" + row["FSCS_SEQ"]
            kind = {"CE": "Central library", "BR": "Branch library"}.get(row["C_OUT_TY"])
            exclusion = None
            if kind is None or row["C_FSCS"] != "Y":
                exclusion = "not a public library branch or central library"
            elif row["GEOSTATUS"] != "E":
                exclusion = "geocode is not an exact match"
            yield (outlet, row["LIBNAME"], row["STABR"], row["LONGITUD"], row["LATITUDE"], kind,
                   row["ADDRESS"] + ", " + row["CITY"], exclusion)


def prepare(path, parser, source_url, retrieved):
    points = []
    seen = set()
    excluded = Counter()
    with zipfile.ZipFile(path) as archive:
        for ident, name, state, lon, lat, kind, address, reason in parser(archive):
            if state not in overlays.STATES:
                excluded["outside lower 48"] += 1
                continue
            if reason:
                excluded[reason] += 1
                continue
            xy = overlays.coords(lon, lat)
            if xy is None:
                excluded["missing or invalid coordinates"] += 1
                continue
            if not name or ident in seen:
                raise ValueError(f"Missing name or duplicate location {ident}")
            seen.add(ident)
            points.append({"id": ident, "name": name, "state": overlays.STATES[state],
                           "longitude": xy[0], "latitude": xy[1], "notes": address,
                           "groups": [{"type": kind, "status": "Listed"}]})

    with TemporaryDirectory(dir=path.parent) as scratch:
        coords_file = Path(scratch) / "points.json"
        attribution_file = Path(scratch) / "counties.json"
        coords_file.write_text(json.dumps(points, ensure_ascii=False), encoding="utf-8")
        subprocess.run(["node", str(ROOT / "scripts/join-overlay-points.cjs"), str(coords_file),
                        str(attribution_file)], check=True)
        counties = json.loads(attribution_file.read_text(encoding="utf-8"))
    for point in points:
        point["countyFips"] = counties.get(point["id"])

    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    return {
        "schemaVersion": 1, "points": points, "excluded": dict(excluded),
        "audit": {"inside atlas county geometry": len(counties), "outside atlas county geometry": len(points) - len(counties)},
        "exclusionsSummary": "; ".join(f"{count:,} {reason}" for reason, count in excluded.items()),
        "sourceFiles": [{"file": path.name, "url": source_url, "sha256": digest}], "retrieved": retrieved,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schools", type=Path, required=True)
    parser.add_argument("--libraries", type=Path, required=True)
    parser.add_argument("--retrieved", required=True)
    args = parser.parse_args()
    out = ROOT / "dist/data/overlays"
    catalog_path = out / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    sources = [
        (args.schools, school_rows, SCHOOL_URL, {
            "id": "schools", "label": "Public schools", "color": "#e8a6c8", "source": "NCES EDGE",
            "sourceUrl": "https://nces.ed.gov/programs/edge/geographic/schoollocations", "period": "2024–25 school year",
            "caveat": "The directory shows locations of public schools. Contact the district for current enrollment boundaries and school status.",
        }),
        (args.libraries, library_rows, LIBRARY_URL, {
            "id": "libraries", "label": "Public libraries", "color": "#97d6de", "source": "IMLS Public Libraries Survey",
            "sourceUrl": "https://www.imls.gov/research-evaluation/surveys/public-libraries-survey-pls", "period": "FY2024",
            "caveat": "Central libraries and fixed branches from the survey. Check with the library for current hours and services.",
        }),
    ]
    prepared = {}
    for path, read, download, spec in sources:
        data = prepare(path, read, download, args.retrieved)
        if not data["points"]:
            raise ValueError(f"No eligible locations in {path}")
        ident = spec["id"]
        spec.update(file=ident + ".json", relatedFamilies=["community"], count=len(data["points"]), retrieved=args.retrieved)
        if ident == "schools":
            fields = ("id", "name", "state", "longitude", "latitude", "countyFips", "notes")
            data["schemaVersion"] = 2
            data["pointFields"] = fields
            data["groups"] = data["points"][0]["groups"]
            data["points"] = [[point[field] for field in fields] for point in data["points"]]
        prepared[ident] = (spec, data)

    entries = {entry["id"]: entry for entry in catalog["overlays"]}
    for ident, (spec, data) in prepared.items():
        entries[ident] = spec
        (out / spec["file"]).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(ident, spec["count"], data["audit"], data["excluded"])
    catalog["overlays"] = list(entries.values())
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
