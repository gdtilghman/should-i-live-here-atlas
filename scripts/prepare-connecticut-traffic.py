"""Rebuild the Connecticut portion of the 2019–2023 traffic layer."""
import csv
import io
import json
import runpy
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import shapefile
import shapely
from shapely.geometry import shape

# Census boundaries and reported locations can differ slightly at roads along
# a municipal line. Require both a matching historical county and proximity
# before using the reported municipality to resolve an otherwise valid point.
BORDER_TOLERANCE_DEGREES = 0.00025


def state_rows(archive, filename):
    members = [name for name in archive.namelist()
               if name.rsplit("/", 1)[-1].lower() == filename]
    if len(members) != 1:
        raise ValueError(f"{archive.filename}: expected one {filename}")
    with archive.open(members[0]) as stream:
        rows = csv.DictReader(io.TextIOWrapper(stream, encoding="latin-1"))
        rows.fieldnames[0] = rows.fieldnames[0].removeprefix("ï»¿")
        for row in rows:
            if int(row["STATE"]) == 9:
                yield row


def town_geometry(path, old_codes):
    result = {}
    with shapefile.Reader(str(path)) as reader:
        for item in reader.iterShapeRecords(fields=["COUSUBFP", "NAME", "COUNTYFP"]):
            row = item.record
            code = row["COUSUBFP"]
            if code not in old_codes:
                continue
            name = row["NAME"].upper()
            assert name not in result, name
            result[name] = (old_codes[code], "09" + row["COUNTYFP"], shape(item.shape.__geo_interface__))
    assert len(result) == 169
    return result


def assign_region(case, tree, ordered, towns):
    lon, lat = float(case["LONGITUD"]), float(case["LATITUDE"])
    valid = -180 <= lon <= 180 and -90 <= lat <= 90
    point = shapely.Point(lon, lat) if valid else None
    hits = [ordered[i] for i in tree.query(point, predicate="covered_by")] if valid else []
    town = towns.get(case["CITYNAME"].strip().upper())
    if len(hits) == 1 and (not town or hits[0] == town[1]):
        return hits[0], "coordinates"

    county = "09" + case["COUNTY"].strip().zfill(3)
    if town and town[0] == county:
        if not valid:
            return town[1], "municipality_without_coordinates"
        if point.distance(town[2]) <= BORDER_TOLERANCE_DEGREES:
            return town[1], "municipality_boundary_check"

    raise ValueError(f"Unresolved FARS case {case['STATE']}/{case['ST_CASE']}: {case['CITYNAME']}; matches {hits}")


def rebuild_traffic(source, towns_path, old_towns, regions, residents):
    existing = runpy.run_path(str(Path(__file__).with_name("prepare-traffic.py")))
    ordered = sorted(regions)
    assert set(ordered) == set(residents)
    tree = shapely.STRtree([regions[code][1] for code in ordered])
    towns = town_geometry(towns_path, old_towns)
    totals = Counter()
    years = {}
    files = []

    for year in existing["FARS_YEARS"]:
        filename = f"FARS{year}NationalCSV.zip"
        path = source / filename
        fingerprint = existing["file_sha256"](path)
        if fingerprint != existing["SHA256"][filename]:
            raise ValueError(f"{filename}: source archive checksum differs from the Atlas snapshot")
        files.append({
            "name": filename,
            "url": f"https://static.nhtsa.gov/nhtsa/downloads/FARS/{year}/National/{filename}",
            "sha256": fingerprint,
        })
        deaths_by_crash = {}
        counts = Counter()
        methods = Counter()
        with ZipFile(path) as archive:
            for crash in state_rows(archive, "accident.csv"):
                case_id, fatalities = crash["ST_CASE"], int(crash["FATALS"])
                assert case_id not in deaths_by_crash and fatalities > 0, (year, case_id)
                code, method = assign_region(crash, tree, ordered, towns)
                counts[code] += fatalities
                methods[method] += fatalities
                deaths_by_crash[case_id] = fatalities
            person_counts = Counter(
                person["ST_CASE"] for person in state_rows(archive, "person.csv")
                if person["INJ_SEV"].strip() == "4"
            )
        assert person_counts == deaths_by_crash, f"{year}: FARS fatal-person totals disagree by case"
        assert len(counts) == 9
        totals.update(counts)
        years[str(year)] = {
            "crashes": len(deaths_by_crash), "deaths": sum(counts.values()),
            "deathsByRegion": dict(sorted(counts.items())), "deathsByAssignment": dict(sorted(methods.items())),
        }

    legacy_records = existing["REPO_ROOT"] / "dist/data/traffic.json"
    legacy = json.loads(legacy_records.read_text(encoding="utf-8"))["datasets"][0]["records"]
    assert sum(totals.values()) == sum(legacy[code]["deaths"] for code in existing["CT_FIPS"])
    records = {
        code: {"status": "available", "value": round(totals[code] / (len(years) * residents[code]) * 100000, 1),
               "reason": None, "deaths": totals[code], "population": residents[code]}
        for code in ordered
    }
    return {"deaths-2019-2023": records}, {"years": years, "sourceFiles": files}
