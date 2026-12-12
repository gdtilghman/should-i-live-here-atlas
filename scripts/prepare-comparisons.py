"""Append comparison-only measures and prepare their Connecticut inputs."""
import argparse
import csv
import hashlib
import io
import json
import math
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
            if field in {"GROC20", "GROCPTH20", "PCT_LACCESS_POP19", "SNAPS23", "SNAPSPTH23"} and code in ids:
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

    snap = {}
    snap_gap = "USDA has no SNAP store rate for Connecticut planning regions. Store counts use former counties."
    for code in ids:
        if code not in data:
            snap[code] = missing(snap_gap)
            continue
        count, rate = data[code]["SNAPS23"], data[code]["SNAPSPTH23"]
        if code.startswith("090"):
            assert rate == "-9999"
            snap[code] = missing("USDA did not publish a store rate for this former county.")
            continue
        if count in {"N/A", "-9999", "-8888"}:
            assert rate == count
            snap[code] = missing("USDA has no published SNAP store count here. A missing count does not mean zero stores.")
        else:
            assert int(count) >= 0 and 0 <= float(rate) < 100
            snap[code] = available(float(rate), storeCount=int(count))
    yield measure("snap-stores-per-1000", "SNAP-authorized stores per 1,000 residents", "stores per 1,000 residents",
                  "2023", snap, name, FEA, file,
                  "USDA counts retailers authorized to accept SNAP, including smaller shops. The rate measures store density. It cannot tell you how far people travel or whether a store is still open.",
                  release="July 2025", connecticutGap=snap_gap)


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


SOCIAL_NEEDS = {
    "FOODINSECU": ("food-insecurity", "Food insecurity among adults",
                    "Modeled share of adults who said food ran out and they could not afford more in the past year."),
    "HOUSINSECU": ("housing-insecurity", "Housing insecurity among adults",
                   "Modeled share of adults unable to pay rent, mortgage or utility bills in the past year. This can include people who stayed in their homes."),
    "LACKTRPT": ("unreliable-transportation", "Adults without reliable transportation",
                 "Modeled share of adults whose lack of reliable transportation kept them from appointments, work or daily needs in the past year."),
    "SHUTUTILITY": ("utility-shutoff-threat", "Adults threatened with a utility shutoff",
                    "Modeled share of adults whose utility company threatened to shut off service in the past year. Service may have stayed on."),
}


def social_needs(path, ids):
    file = source(path, "https://data.cdc.gov/api/views/swc5-untb/rows.csv?accessType=DOWNLOAD",
                  "2dc8d4ae93543a217973bdc2d774855134ca01d8adf00c77a082acc4b8ce3377")
    by_measure = {key: defaultdict(dict) for key in SOCIAL_NEEDS}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            code = r["LocationID"]
            if r["MeasureId"] not in SOCIAL_NEEDS or code not in ids:
                continue
            pairs = by_measure[r["MeasureId"]]
            kind = r["DataValueTypeID"]
            assert r["Year"] == "2023" and r["Data_Value_Unit"] == "%" and kind not in pairs[code]
            value, low, high = (float(r[k]) for k in ("Data_Value", "Low_Confidence_Limit", "High_Confidence_Limit"))
            assert 0 <= low <= value <= high <= 100
            pairs[code][kind] = value, low, high
    for measure_id, pairs in by_measure.items():
        key, title, definition = SOCIAL_NEEDS[measure_id]
        gap = ("CDC has no 2023 estimate here. The survey question was optional and coverage varies by state."
               if measure_id != "FOODINSECU" else CDC_GAP)
        assert len(pairs) == 2263 and len({k[:2] for k in pairs}) == 37
        records = {}
        for code in ids:
            if code not in pairs:
                records[code] = missing(OLD_CT if code.startswith("09") else gap)
                continue
            assert set(pairs[code]) == {"AgeAdjPrv", "CrdPrv"}
            v, lo, hi = pairs[code]["AgeAdjPrv"]
            crude, a, b = pairs[code]["CrdPrv"]
            records[code] = available(v, low=lo, high=hi, crude=crude, crudeLow=a, crudeHigh=b)
        yield measure(key, title, "% of adults, age-adjusted", "2023 BRFSS", records,
                      "CDC PLACES, 2025 release", "https://data.cdc.gov/d/swc5-untb", file,
                      definition + " Coverage is limited to 37 lower-48 states. The map adjusts for age. CDC advises against ranking overall health.",
                      shortLabel=title, measureId=measure_id)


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


ACS_FILES = {
    "B25002": "eb98debfe8e8533e9a8e647a8c5dca5dbe11401c4de4e4449b4a2ba7dc75620f",
    "B17001": "707adda8aaff136382f4fe0858617d09062da48b1a3d2ab2e9a1047def09b531",
    "B25103": "ba3a7cd0955d1d94d8e34632ba9e5e41780a97d4820fa7c534d23da7dfe2e1c8",
    "B25077": "89eb2153764a2330b23959d8bbc29b3a8f3016f087b990f2a8ea0d5096d9a816",
}


def acs_rows(directory, table, ids):
    path = directory / f"acs-{table.lower()}-2024-5y.dat"
    base = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/"
    file = source(path, base + f"acsdt5y2024-{table.lower()}.dat", ACS_FILES[table])
    data = {}
    ids = set(ids)
    with path.open(encoding="utf-8", newline="") as fh:
        rows = csv.reader(fh, delimiter="|")
        size = {"B25002": 3, "B17001": 2}.get(table, 1)
        header = ["GEO_ID"] + [f"{table}_{col}{i:03d}" for i in range(1, size + 1) for col in "EM"]
        actual = next(rows)
        assert actual[:len(header)] == header
        for row in rows:
            code = row[0][-5:]
            if row[0] == "0500000US" + code and code in ids:
                assert code not in data
                data[code] = tuple(map(int, row[1:len(header)]))
    assert set(data) == {k for k in ids if not k.startswith("090")}
    return file, data


def economy(directory, connecticut, ids):
    period = "2020–2024 ACS 5-year"
    bureau = "U.S. Census Bureau, ACS table "
    url = "https://api.census.gov/data/2024/acs/acs5/groups/"
    for table, key, title, unit, note in [
        ("B25002", "housing-vacancy", "Housing vacancy rate", "% of housing units",
         "All vacant homes, including seasonal and occasional use, divided by all housing units. Only some vacant homes are available to rent or buy."),
        ("B17001", "poverty-rate", "Residents below the poverty line", "% of people with poverty status determined",
         "Share below the federal poverty threshold in the past year among people for whom Census determined poverty status. Thresholds vary by household composition."),
    ]:
        file, data = acs_rows(directory, table, ids)
        records = {}
        for code in ids:
            if code not in data:
                records[code] = missing(OLD_CT)
                continue
            total, total_moe, n, n_moe, *vacant = data[code]
            if vacant:
                assert total == n + vacant[0]
                n, n_moe = vacant
            assert 0 <= n <= total and total > 0 and min(total_moe, n_moe) >= 0
            # Census subset-proportion approximation, with ratio fallback.
            p = n / total
            variance = n_moe**2 - (p * total_moe)**2
            if variance < 0:
                variance = n_moe**2 + (p * total_moe)**2
            records[code] = available(round(100 * p, 6), numerator=n, denominator=total,
                                      moe=round(100 * math.sqrt(variance) / total, 6))
        yield measure(key, title, unit, period, records, bureau + table, url + table + ".html",
                      file, note + " The approximate 90% margin is in percentage points.", confidenceLevel=90)

    tax_file, taxes = acs_rows(directory, "B25103", ids)
    value_file, homes = acs_rows(connecticut / "acs", "B25077", ids)
    bills, shares = {}, {}
    for code in ids:
        if code not in taxes:
            bills[code] = shares[code] = missing(OLD_CT)
            continue
        bill, moe = taxes[code]
        home, home_moe = homes[code]
        if bill == -666666666:
            assert moe == -222222222
            bills[code] = shares[code] = dict(status="suppressed", value=None,
                                              reason="Census could not publish a median property tax bill here.")
        elif moe == -333333333:
            assert bill in (199, 10001)
            bound = "under $200" if bill == 199 else "over $10,000"
            bills[code] = shares[code] = missing(
                f"Census reports the median annual bill only as {bound}. An exact amount and percentage are unavailable.")
        else:
            assert bill >= 0 and moe >= 0
            bills[code] = available(bill, moe=moe)
            if home == -666666666:
                shares[code] = dict(status="suppressed", value=None,
                                    reason="Census could not publish a median home value here.")
            else:
                assert home > 0 and home_moe >= 0
                shares[code] = available(round(100 * bill / home, 6), medianTax=bill, medianHomeValue=home)
    yield measure("median-property-tax", "Median annual property tax bill", "dollars per year",
                  period, bills, bureau + "B25103", url + "B25103.html", tax_file,
                  "Median yearly real estate taxes paid for owner-occupied homes, including those without mortgages. An individual property’s bill can differ.", confidenceLevel=90)
    share = measure("property-tax-share", "Estimated property tax as a share of home value",
                    "% of median home value", period, shares, "U.S. Census Bureau, ACS tables B25103 and B25077",
                    url + "B25103.html", tax_file,
                    "Median annual property tax divided by median home value for owner-occupied homes. This compares two county medians. It cannot tell you the local tax rate or the bill for a specific home.")
    share["sourceFiles"].append(value_file)
    yield share


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "work/new")
    parser.add_argument("--connecticut", type=Path, default=ROOT / "work/connecticut")
    parser.add_argument("--economy", type=Path, default=ROOT / "work/seven/acs")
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
        "community": [*housing(args.source / "acs", ids), *economy(args.economy, args.connecticut, ids)],
        "places": list(social_needs(args.source / "places.csv", ids)),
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
