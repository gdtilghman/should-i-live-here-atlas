#!/usr/bin/env python3
"""Build a region-versioned Atlas from the legacy snapshot plus exact Connecticut source rows."""
import argparse
import csv
import hashlib
import json
import math
import runpy
from collections import Counter, defaultdict
from pathlib import Path

import shapefile
import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dist/data"
VERSION = "ct-2023"
REGIONS = {f"09{k}0" for k in range(11, 20)}
LEGACY = {f"090{k:02d}" for k in range(1, 16, 2)}
CENSUS = "https://www2.census.gov/geo/tiger/"
TIGER = "tl_2023_us_county.zip"
TOWNS_OLD = "tl_2021_09_cousub.zip"
TOWNS_NEW = "tl_2023_09_cousub.zip"
POPULATION_URL = "https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/acsdt5y2023-b01003.dat"
CDC = "https://data.cdc.gov/resource/fu4u-a9bh.csv?$where=stateabbr%3D%27CT%27&$limit=5000"
BLS = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
SOURCES = {
    TIGER: CENSUS + "TIGER2023/COUNTY/" + TIGER,
    TOWNS_OLD: CENSUS + "TIGER2021/COUSUB/" + TOWNS_OLD,
    TOWNS_NEW: CENSUS + "TIGER2023/COUSUB/" + TOWNS_NEW,
    "population.dat": POPULATION_URL,
    "places-ct.csv": CDC,
    "nri-ct.json": "https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Counties/FeatureServer/0/query",
    "wildfire.xlsx": "https://wildfirerisk.org/wp-content/uploads/2026/04/wrc_download_20260415.xlsx",
    "bls-0.json": BLS,
    "bls-1.json": BLS,
    "healthcare.csv": "https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_PC.csv",
}
GAPS = {
    "cancer": "The pinned NCI/CDC cancer release uses Connecticut’s former counties. Rates and trends need published planning-region data or age-specific counts that support the same calculations.",
    "broadband": "The pinned FCC source reports Connecticut’s former counties. A planning-region estimate needs the same service definition and resident counts.",
    "air": "The pinned CDC source reports population-weighted values for Connecticut’s former counties. Planning-region values need equivalent tract or grid estimates and population weights.",
    "water": "The pinned water data cannot assign each public water system’s served population to the planning regions.",
    "storms": "The historical storm series counts county reports. Connecticut planning-region counts need an audited rule for reports that cross the new boundaries.",
    "crime": "The pinned FBI agency reports need a verified town-to-region assignment and coverage check under the same rules used for other areas.",
}
READY = {"food", "disasters", "community", "places", "employment", "healthcare", "hazards", "wildfire", "traffic", "climate"}
GEO_NOTE = "2021 Census counties and county equivalents, with 2023 Census planning regions in Connecticut."


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def load_script(name):
    return runpy.run_path(str(ROOT / "scripts" / name))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def surfaces(geometry):
    if geometry.geom_type == "Polygon":
        return [geometry] if not geometry.is_empty else []
    if geometry.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for part in geometry.geoms for p in surfaces(part)]
    return []


def load_regions(source):
    with shapefile.Reader(str(source / TIGER)) as reader:
        rows = {
            row.record["GEOID"]: (row.record["NAMELSAD"], shape(row.shape.__geo_interface__))
            for row in reader.iterShapeRecords(fields=["STATEFP", "GEOID", "NAMELSAD"])
            if row.record["STATEFP"] == "09"
        }
    assert set(rows) == REGIONS
    assert all(geom.is_valid for _, geom in rows.values())
    return rows


def build_geography(baseline, regions):
    # Keep the existing Connecticut exterior exactly, including coastal water
    # and shared state borders. Only the new internal lines come from TIGER.
    old = [f for f in baseline["features"] if f["properties"]["state"] == "09"]
    assert {f["properties"]["fips"] for f in old} == LEGACY
    outline = unary_union([shape(f["geometry"]) for f in old])
    ids = sorted(regions)
    full = [regions[code][1] for code in ids]
    assert shapely.coverage_is_valid(full)
    simplified = shapely.coverage_simplify(full, 0.0001)
    parts = [unary_union(surfaces(geom.intersection(outline))) for geom in simplified]
    gaps = outline.difference(unary_union(parts))
    assert gaps.area < outline.area * 0.001, gaps.area
    for part in surfaces(gaps):
        nearest = min(range(len(parts)), key=lambda i: (
            parts[i].distance(part), -parts[i].boundary.intersection(part.boundary).length
        ))
        parts[nearest] = unary_union([parts[nearest], part])
    assert all(part.is_valid and not part.is_empty for part in parts)
    assert outline.symmetric_difference(unary_union(parts)).area < 1e-10
    assert math.isclose(sum(p.area for p in parts), outline.area, abs_tol=1e-10)
    new = [
        {"type": "Feature", "properties": {"fips": code, "state": "09", "name": regions[code][0], "stateName": "Connecticut"},
         "geometry": mapping(shapely.orient_polygons(geom, exterior_cw=True))}
        for code, geom in zip(ids, parts)
    ]
    features = [f for f in baseline["features"] if f["properties"]["state"] != "09"] + new
    features.sort(key=lambda f: f["properties"]["fips"])
    assert len({f["properties"]["fips"] for f in features}) == 3108
    return {"type": "FeatureCollection", "features": features, "source": GEO_NOTE,
            "sourceUrl": SOURCES[TIGER], "geographyVersion": VERSION}


def town_fips(path):
    with shapefile.Reader(str(path)) as reader:
        result = {
            row["COUSUBFP"]: row["STATEFP"] + row["COUNTYFP"]
            for row in reader.iterRecords(fields=["COUSUBFP", "STATEFP", "COUNTYFP", "NAME"])
            if row["NAME"] != "County subdivisions not defined" and row["COUSUBFP"] != "00000"
        }
    return result


def get_legacy(source, baseline):
    old, new = (town_fips(source / p) for p in (TOWNS_OLD, TOWNS_NEW))
    assert len(old) == len(new) == 169 and old.keys() == new.keys(), (len(old), len(new))
    mapping = defaultdict(set)
    for town in old:
        mapping[old[town]].add(new[town])
    assert set(mapping) == LEGACY and set.union(*mapping.values()) == REGIONS
    return {
        f["properties"]["fips"]: {"name": f["properties"]["name"], "regions": sorted(mapping[f["properties"]["fips"]])}
        for f in baseline["features"] if f["properties"]["fips"] in LEGACY
    }


def housing(source):
    funcs = load_script("prepare-community.py")
    acs = source / "acs"
    def table(id):
        return acs / f"acs-{id.lower()}-2024-5y.dat"
    return {
        "rent-burden": funcs["burden"](table("B25070"), REGIONS),
        "commute": funcs["derived_commute"](table("B08013"), table("B08303"), REGIONS),
        "median-rent": funcs["median_table"](table("B25064"), REGIONS, "B25064"),
        "median-home-value": funcs["median_table"](table("B25077"), REGIONS, "B25077"),
        "owner-cost-burden": funcs["burden"](table("B25091"), REGIONS, owner=True),
    }


def adult_health(source):
    parser = load_script("prepare-places.py")
    path = source / "places-ct.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = {name.lower().replace("_", ""): name for name in reader.fieldnames}
        required = {name: columns[name.lower().replace("_", "")] for name in parser["REQUIRED_COLUMNS"]}
        rows = [{field: row[column] for field, column in required.items()} for row in reader]
    data, count = parser["_parse_rows"](rows, path)
    assert count == len(REGIONS) * len(parser["MEASURES"]) * 2
    result = {}
    for measure in parser["MEASURES"]:
        records = {}
        for code in REGIONS:
            age = data[(code, measure["MeasureId"], parser["AGE_ADJUSTED_TYPE"])]
            crude = data[(code, measure["MeasureId"], parser["CRUDE_TYPE"])]
            assert age["suppressed"] == crude["suppressed"]
            if age["suppressed"]:
                records[code] = {"status": "suppressed", "value": None, "reason": age["reason"]}
            else:
                records[code] = {"status": "available", "value": age["value"], "low": age["low"],
                                 "high": age["high"], "crude": crude["value"], "crudeLow": crude["low"],
                                 "crudeHigh": crude["high"], "reason": None}
        result[measure["id"]] = records
    return result


def labor_force(source, regions):
    data = defaultdict(dict)
    for filename in ("bls-0.json", "bls-1.json"):
        reply = read(source / filename)
        assert reply["status"] == "REQUEST_SUCCEEDED" and not reply["message"]
        for series in reply["Results"]["series"]:
            code, field = series["seriesID"][5:10], series["seriesID"][-2:]
            assert code in REGIONS and field in {"03", "04", "05", "06"} and field not in data[code]
            annual, = [d for d in series["data"] if (d["year"], d["period"]) == ("2025", "M13")]
            assert annual["periodName"] == "Annual"
            data[code][field] = annual["value"]
    assert data.keys() == REGIONS
    records = {}
    for code, values in data.items():
        rate = float(values["03"])
        jobless, employed, labor = (int(values[f]) for f in ("04", "05", "06"))
        assert labor > 0 and abs(jobless + employed - labor) <= 1
        assert abs(rate - (100 * jobless / labor)) <= 0.051
        records[code] = {"status": "available", "value": rate, "count": None, "low": None, "high": None,
                         "moe": None, "laborForce": labor, "employed": employed, "unemployed": jobless,
                         "sourceName": regions[code][0], "reason": None}
    return {"unemployment-rate": records}


def healthcare(source):
    x = load_script("prepare-healthcare.py")
    _, _, scores, whole, proposed, seen = x["read_source"](source / "healthcare.csv")
    records = {}
    for code in REGIONS:
        assert code in seen
        assert scores[code], f"{code}: verify source coverage before publishing no designation"
        records[code] = {"status": "available", "value": max(scores[code]),
                         "componentBasis": "whole-county" if code in whole else "sub-county",
                         "components": len(scores[code]), "proposedForWithdrawal": proposed.get(code, 0)}
    return {"hpsa-primary-care": records}


def hazards(source):
    parser = load_script("prepare-hazards.py")
    rows = [f["attributes"] for f in read(source / "nri-ct.json")["features"]]
    assert len(rows) == 9 and {r["STCOFIPS"] for r in rows} == REGIONS
    assert {r["NRI_VER"] for r in rows} == {parser["VERSION_LABEL"]}
    result = {}
    for key, (field, _) in parser["HAZARDS"].items():
        records = {}
        for row in rows:
            rate = row[f"{field}_ALRB"]
            status, reason = parser["source_status"](rate, row[f"{field}_EALR"])
            if status == "available":
                assert row["BUILDVALUE"] > 0
                assert math.isclose(rate, row[f"{field}_EALB"] / row["BUILDVALUE"], rel_tol=1e-10, abs_tol=1e-14)
            record = {"status": status, "value": rate * 10000 if status == "available" else None,
                      "low": None, "high": None, "count": None}
            if reason:
                record["reason"] = reason.replace("the county", "this planning region")
            records[row["STCOFIPS"]] = record
        result[key] = records
    return result


def wildfire(source):
    x = load_script("prepare-wildfire.py")
    path = source / "wildfire.xlsx"
    assert sha(path).upper() == x["EXPECTED_SHA256"]
    values = x["read_source_rows"](path)
    return {d["id"]: d["records"] for d in x["build_datasets"](REGIONS, values, "2026-12-01")}


def population(source):
    with (source / "population.dat").open(newline="", encoding="utf-8") as handle:
        records = {r["GEO_ID"][-5:]: int(r["B01003_E001"]) for r in csv.DictReader(handle, delimiter="|")
                   if r["GEO_ID"].startswith("0500000US") and r["GEO_ID"][-5:] in REGIONS}
    assert records.keys() == REGIONS and all(value > 0 for value in records.values())
    return records


def traffic(source, regions, residents):
    parser = load_script("prepare-connecticut-traffic.py")
    old_towns = town_fips(source / TOWNS_OLD)
    return parser["rebuild_traffic"](source / "fars", source / TOWNS_NEW, old_towns, regions, residents)


def migration_note(family, note):
    if not note or family not in {"community", "hazards"}:
        return note
    return note.replace(" Connecticut is unavailable because the survey uses planning regions, not the older counties this atlas uses.", "").replace(
        " Connecticut is unavailable because FEMA uses planning regions, not the older counties this atlas uses.", "")


def join_points(directory, regions):
    ids = sorted(regions)
    tree = shapely.STRtree([regions[code][1] for code in ids])
    catalog = read(directory / "catalog.json")
    audit = {}
    for entry in catalog["overlays"]:
        path = directory / entry["file"]
        payload = read(path)
        compact = payload.get("schemaVersion") == 2
        fields = ("state", "longitude", "latitude", "countyFips")
        state, lon, lat, county = [payload["pointFields"].index(name) for name in fields] if compact else fields
        matches = Counter()
        changed = False
        for row in payload["points"]:
            if row[state] != "09":
                continue
            if not compact and county not in row:
                matches["coordinateOnly"] += 1
                continue
            found = tree.query(shapely.Point(row[lon], row[lat]), predicate="covered_by")
            # Stable tie break if a source point is exactly on a region border.
            code = ids[min(found)] if len(found) else None
            changed |= row[county] != code
            row[county] = code
            matches["matched" if code else "outside"] += 1
        if changed:
            write(path, payload)
        audit[entry["id"]] = dict(matches)
    return audit


def migrate_families(regional, baseline, scratch, notes):
    shards = load_script("build-shards.py")
    audit = {}
    assert set(regional) == READY and READY | GAPS.keys() == set(shards["FAMILIES"])
    for family in shards["FAMILIES"]:
        payload = read(baseline / f"{family}.json")
        payload["note"] = migration_note(family, payload.get("note"))
        if family == "traffic":
            payload["note"] = payload["note"].replace("in the county", "in the county or planning region").replace(
                "the county's roads", "roads in the area")
        if family == "climate":
            payload["note"] = payload["note"].replace("across a county", "across an area").replace("in the county", "in that area")
        expected = {d["id"] for d in payload["datasets"]}
        assert family not in READY or regional[family].keys() == expected
        audit[family] = {}
        for dataset in payload["datasets"]:
            identifier = dataset["id"]
            original = dataset["records"]
            assert {k for k in original if k.startswith("09")} == LEGACY
            if family in READY:
                incoming = regional[family][identifier]
            else:
                gap = dataset.get("connecticutGap") or GAPS[family]
                incoming = {code: {"status": "unavailable", "value": None, "reason": gap} for code in REGIONS}
                dataset["connecticutGap"] = gap
            assert set(incoming) == REGIONS
            assert all(bool(row.get("reason")) for row in incoming.values() if row["status"] != "available")
            dataset["records"] = {**{k: v for k, v in original.items() if k not in LEGACY}, **incoming}
            dataset["note"] = migration_note(family, dataset.get("note"))
            if family == "traffic":
                dataset["note"] = ("Average annual deaths in crashes on public roads per 100,000 residents. "
                                   "Details show the death count and population. Connecticut rates use FARS crash "
                                   "locations and reported towns assigned to 2023 planning regions.")
                dataset["method"] = dataset["method"].replace("located in the county,", "located in the county or planning region,")
            if family == "climate":
                dataset["note"] = (dataset["note"].replace("the county's", "the area's")
                                   .replace("the county", "the area").replace("a county", "an area")
                                   .replace("county-average", "area-average")) + notes["climate"]
                dataset["unit"] = dataset["unit"].replace("a county-average", "an area-average")
            if family == "disasters":
                dataset["note"] += notes["disasters"]
            if "geographyVintage" in dataset:
                dataset["geographyVintage"] = GEO_NOTE
            nums = [r["value"] for r in dataset["records"].values() if r["status"] == "available"]
            dataset["min"], dataset["max"] = min(nums), max(nums)
            audit[family][identifier] = dict(sorted(Counter(r["status"] for r in incoming.values()).items()))
        write(scratch / f"{family}.json", payload)
    assert sum(map(len, audit.values())) == 92
    assert sum(bool(c.get('available')) for family in audit.values() for c in family.values()) == 67
    return shards, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "work/connecticut")
    args = parser.parse_args()
    source = args.source
    out = DATA / "atlas-ct-2023"
    regions = load_regions(source)
    baseline = read(DATA / "counties.geojson")
    geography = build_geography(baseline, regions)
    retired = get_legacy(source, baseline)
    residents = population(source)
    traffic_records, traffic_audit = traffic(source, regions, residents)
    climate = load_script("prepare-connecticut-climate.py")
    climate_records, climate_audit = climate["rebuild_climate"](source / "climate", regions, source / TOWNS_OLD)
    disasters = load_script("prepare-connecticut-disasters.py")
    disaster_records, disaster_audit = disasters["rebuild_disasters"](
        source / "fema-all.csv", read(DATA / "disasters.json"), retired)
    food = load_script("prepare-food-access.py")
    region_codes = {name: code for code, (name, _) in regions.items()}
    food_records = food["build"](source / "sram-2025.zip", REGIONS, ct_regions=region_codes)
    regional = {"food": food_records, "community": housing(source), "places": adult_health(source),
                "employment": labor_force(source, regions), "healthcare": healthcare(source),
                "hazards": hazards(source), "wildfire": wildfire(source), "traffic": traffic_records,
                "climate": climate_records, "disasters": disaster_records}
    for family, records in read(source / "comparisons.json").items():
        assert regional[family].keys().isdisjoint(records)
        regional[family].update(records)
    scratch = source / "families"
    notes = {"climate": climate["REGION_NOTE"], "disasters": disasters["NOTE"]}
    shards, audit = migrate_families(regional, DATA, scratch, notes)
    write(scratch / "counties.geojson", geography)
    write(out / "counties.geojson", geography)
    encoding = load_script("build-geometry.py")
    compact = encoding["encode"](geography, encoding["DEFAULT_QUANTIZATION"])
    compact.update({key: geography[key] for key in ("source", "sourceUrl", "geographyVersion")})
    assert encoding["verify"](geography, compact)
    write(out / "counties.qd.json", compact)
    manifest, _ = shards["build"](scratch, out / "layers", verbose=False)
    manifest["geographyVersion"] = VERSION
    write(out / "layers/manifest.json", manifest)
    assert shards["verify"](scratch, out / "layers")
    sidecar = {"version": VERSION, "source": GEO_NOTE, "sourceUrl": SOURCES[TIGER],
               "population": residents, "retired": retired,
               "sources": {name: {"url": url, "sha256": sha(source / name)} for name, url in SOURCES.items()},
               "coverage": audit, "trafficReconciliation": traffic_audit, "climateReconciliation": climate_audit,
               "disasterReconciliation": disaster_audit,
               "overlayAttribution": join_points(DATA / "overlays", regions)}
    write(out / "connecticut.json", sidecar)
    for family, measures in audit.items():
        print(f"{family}: {len(measures)} measures, {sum(c.get('available', 0) for c in measures.values())} numeric region values")


if __name__ == "__main__":
    main()
