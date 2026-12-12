"""Append six comparison-only measures and prepare their Connecticut inputs."""
import argparse
import csv
import hashlib
import io
import json
import runpy
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dist/data"
FEA = "https://www.ers.usda.gov/data-products/food-environment-atlas"
CT_GAP = "USDA reports this measure for former Connecticut counties only."
CDC_GAP = "CDC has no 2023 food insecurity estimate here. The survey question was optional and coverage varies by state."
OLD_CT = "The survey reports Connecticut planning regions instead of the former counties."


def source(path, url, digest):
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == digest, path
    return {"url": url, "sha256": digest}


def missing(reason):
    return {"status": "unavailable", "value": None, "reason": reason}


def available(value, **fields):
    return {"status": "available", "value": value, **fields}


def measure(key, title, unit, period, records, name, page, file, note, **extra):
    values = [row["value"] for row in records.values() if row["status"] == "available"]
    return dict(id=key, title=title, unit=unit, period=period, records=records,
                source=name, sourceUrl=page, sourceFiles=[file], citation=f"{name}, {period}.",
                note=note, scoreEligible=False, min=min(values), max=max(values), **extra)


def groceries(path, ids):
    file = source(path, "https://www.ers.usda.gov/media/5570/food-environment-atlas-csv-files.zip?v=86454",
                  "99750f549a3dd84222934dae77767724968a86b36f2cf15b3985bb6f0e863b8d")
    data = defaultdict(dict)
    with ZipFile(path) as z, z.open("StateAndCountyData.csv") as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")):
            code, field = row["FIPS"].zfill(5), row["Variable_Code"]
            if field in {"GROC20", "GROCPTH20", "PCT_LACCESS_POP19"} and code in ids:
                assert field not in data[code], (code, field)
                data[code][field] = row["Value"]
    stores, distance = {}, {}
    for code in ids:
        if code not in data:
            assert code.startswith("09") and code[2] == "1"
            stores[code], distance[code] = missing(CT_GAP), missing(CT_GAP)
            continue
        row = data[code]
        pct = float(row["PCT_LACCESS_POP19"])
        assert 0 <= pct <= 100
        distance[code] = available(pct)
        if row["GROCPTH20"] in {"N/A", "-9999", "-8888"}:
            assert row["GROC20"] == row["GROCPTH20"]
            stores[code] = missing("USDA has no published grocery store count here. Small counts may be withheld.")
        else:
            n, rate = int(row["GROC20"]), float(row["GROCPTH20"])
            assert n >= 0 and 0 <= rate < 100
            stores[code] = available(rate, storeCount=n)
    name = "USDA Economic Research Service, Food Environment Atlas"
    yield measure("grocery-stores-per-1000", "Grocery stores per 1,000 residents", "stores per 1,000 residents",
                  "2020", stores, name, FEA, file,
                  "Supermarkets and smaller grocery stores in the area. USDA excludes convenience stores, supercenters and warehouse clubs. A missing count does not mean there are no stores.",
                  release="July 2025", connecticutGap=CT_GAP)
    yield measure("low-grocery-access", "Residents far from a large food store", "% of residents",
                  "2019 stores, 2010 population", distance, name, FEA, file,
                  "Residents more than 1 mile from a supermarket or large food store in urban areas, or 10 miles in rural areas. USDA used straight-line distance. This cannot locate the nearest store to an address.",
                  release="July 2025", connecticutGap=CT_GAP)


def low_access(path, ids, regions):
    sram = runpy.run_path(str(ROOT / "scripts/prepare-food-access.py"))
    file = source(path, sram["ARCHIVE"], sram["SHA256"])
    with ZipFile(path) as z:
        read = sram["read_tracts"]
        people = read(z, "SRAM General Tract Characteristics Data.csv", ["POP2020", "County24"])
        flags = read(z, "SRAM Driving Distance Data.csv", ["DD_SRAM_LILATracts_1And10", "County24"])
    assert people.keys() == flags.keys() and len(flags) == 84119
    totals, flagged = Counter(), Counter()
    for tract, (population, name) in people.items():
        code = tract[:5]
        if code not in ids:
            continue
        flag, other_name = flags[tract]
        n = int(population)
        assert n >= 0 and name == other_name and (flag in ("0", "1") or (flag == "" and n == 0))
        # Keep the two Connecticut vintages separate. Each map uses only one.
        for target in ([code, regions[name]] if code.startswith("09") else [code]):
            totals[target] += n
            if flag == "1":
                flagged[target] += n
    assert set(totals) == set(ids) and min(totals.values()) > 0
    records = {k: available(round(100 * flagged[k] / totals[k], 6), tractResidents=flagged[k],
                            population2020=totals[k]) for k in ids}
    return measure("low-income-low-access", "Residents in low-income tracts with limited SNAP retailer access",
                   "% of residents", "June 2025 stores, 2020 population", records,
                   "USDA Economic Research Service, SNAP-authorized Retailer Access Map", sram["SOURCE"], file,
                   "Share living in low-income tracts where at least 500 people or 33% of residents live over 1 road mile from a SNAP retailer in urban areas or 10 miles in rural areas. All residents of qualifying tracts count.",
                   release="July 2026")


def insecurity(path, ids):
    file = source(path, "https://data.cdc.gov/api/views/swc5-untb/rows.csv?accessType=DOWNLOAD",
                  "2dc8d4ae93543a217973bdc2d774855134ca01d8adf00c77a082acc4b8ce3377")
    pairs = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            code = r["LocationID"]
            if r["MeasureId"] != "FOODINSECU" or code not in ids:
                continue
            kind = r["DataValueTypeID"]
            assert r["Year"] == "2023" and r["Data_Value_Unit"] == "%" and kind not in pairs[code]
            value, low, high = (float(r[k]) for k in ("Data_Value", "Low_Confidence_Limit", "High_Confidence_Limit"))
            assert 0 <= low <= value <= high <= 100
            pairs[code][kind] = value, low, high
    assert len(pairs) == 2263 and len({k[:2] for k in pairs}) == 37
    records = {}
    for code in ids:
        if code not in pairs:
            records[code] = missing(OLD_CT if code.startswith("09") else CDC_GAP)
            continue
        assert set(pairs[code]) == {"AgeAdjPrv", "CrdPrv"}
        v, lo, hi = pairs[code]["AgeAdjPrv"]
        crude, a, b = pairs[code]["CrdPrv"]
        records[code] = available(v, low=lo, high=hi, crude=crude, crudeLow=a, crudeHigh=b)
    return measure("food-insecurity", "Food insecurity among adults", "% of adults, age-adjusted",
                   "2023 BRFSS", records, "CDC PLACES, 2025 release", "https://data.cdc.gov/d/swc5-untb", file,
                   "Modeled share of adults who said food ran out and they could not afford more in the past year. Coverage is limited to 37 lower-48 states. The map adjusts for age. CDC advises against ranking overall health.",
                   shortLabel="Food insecurity among adults", measureId="FOODINSECU")


def housing(directory, ids):
    read = runpy.run_path(str(ROOT / "scripts/prepare-community.py"))["median_table"]
    for table, key, title, unit, digest, note in [
        ("B19013", "median-household-income", "Median household income", "2024 dollars per year",
         "b25a176b0e6c339b6f3a2a0d3d8446bf06f5f080b4395993ec9a8313efb1c229",
         "Annual household income in inflation-adjusted 2024 dollars. Half of households earned more and half earned less."),
        ("B25001", "housing-units", "Total housing units", "housing units",
         "c0833c328f5db6510541e112e6d6b7688cbadd186c2cf24ddb3c41114ec950ef",
         "Includes occupied and vacant housing units. This total does not indicate how many homes are for sale or rent.")
    ]:
        path = directory / f"acs-{table.lower()}-2024-5y.dat"
        url = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/"
        file = source(path, url + f"acsdt5y2024-{table.lower()}.dat", digest)
        records = read(path, ids, table)
        assert all(v["status"] != "unavailable" or k.startswith("090") for k, v in records.items())
        yield measure(key, title, unit, "2020–2024 ACS 5-year", records, f"U.S. Census Bureau, ACS table {table}",
                      f"https://api.census.gov/data/2024/acs/acs5/groups/{table}.html", file, note, confidenceLevel=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "work/new")
    parser.add_argument("--connecticut", type=Path, default=ROOT / "work/connecticut")
    args = parser.parse_args()
    geo = json.loads((DATA / "counties.geojson").read_text())
    legacy = sorted(f["properties"]["fips"] for f in geo["features"])
    current = json.loads((DATA / "atlas-ct-2023/counties.geojson").read_text())
    regions = {p["name"]: p["fips"] for p in (f["properties"] for f in current["features"]) if p["state"] == "09"}
    assert len(regions) == 9 and len(legacy) == 3107
    ids = sorted(set(legacy) | set(regions.values()))
    layers = {
        "food": [*groceries(args.source / "fea.zip", ids),
                 low_access(args.connecticut / "sram-2025.zip", ids, regions)],
        "community": list(housing(args.source / "acs", ids)),
        "places": [insecurity(args.source / "places.csv", ids)],
    }
    regional = {}
    for family, additions in layers.items():
        path = DATA / f"{family}.json"
        payload = json.loads(path.read_text())
        keys = {d["id"] for d in additions}
        payload["datasets"] = [d for d in payload["datasets"] if d["id"] not in keys]
        regional[family] = {}
        for d in additions:
            records = d["records"]
            regional[family][d["id"]] = {k: records.pop(k) for k in sorted(regions.values())}
            assert sorted(records) == legacy
            values = [r["value"] for r in records.values() if r["status"] == "available"]
            d["min"], d["max"] = min(values), max(values)
            print(d["id"], len(values), "legacy values")
        payload["datasets"].extend(additions)
        path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    (args.connecticut / "comparisons.json").write_text(json.dumps(regional, indent=2) + "\n")


if __name__ == "__main__":
    main()
