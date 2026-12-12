# Pack the atlas layers into compact files for the MCP server (mcp/src/data).
import json
import sys
from array import array
from pathlib import Path

STATUS_CODES = [
    "available",
    "suppressed",
    "unavailable",
    "not-applicable",
    "policy",
    "not_designated",
]
STATUS_TO_CODE = {status: i for i, status in enumerate(STATUS_CODES)}
COUNTY_COUNT = 3108
# Outside Connecticut the traffic layer retains the ACS population. Region
# population is read directly from the same ACS release.
POPULATION_LAYER = "traffic-deaths-2019-2023.json"
POPULATION_SOURCE = "US Census Bureau American Community Survey, 2019-2023 5-year estimates, table B01003"


def load_json(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_finite_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value == value
        and value != float("inf")
        and value != float("-inf")
    )


def main():
    script_path = Path(__file__).resolve()
    repo_root = script_path.parent.parent
    atlas_dir = repo_root / "dist" / "data" / "atlas-ct-2023"
    layers_dir = atlas_dir / "layers"

    manifest = load_json(layers_dir / "manifest.json")
    counties_data = load_json(atlas_dir / "counties.qd.json")
    connecticut = load_json(atlas_dir / "connecticut.json")

    county_rows = []
    for feature in counties_data["features"]:
        p = feature["p"]
        county_rows.append(
            {
                "fips": p[0],
                "state": p[1],
                "name": p[2],
                "stateName": p[3],
            }
        )
    county_rows.sort(key=lambda row: row["fips"])

    population = load_json(layers_dir / POPULATION_LAYER)["records"]
    for row in county_rows:
        fips = row["fips"]
        value = connecticut["population"].get(fips, (population.get(fips) or {}).get("population"))
        row["population"] = value if is_finite_number(value) else None

    if len(county_rows) != COUNTY_COUNT:
        raise SystemExit(f"Expected {COUNTY_COUNT} counties, found {len(county_rows)}")

    measures = []
    layer_files = []

    for family_name, family in manifest["families"].items():
        family_note = family.get("note") or ""
        family_source_url = family.get("sourceUrl") or ""
        family_citation = family.get("citation") or ""

        for dataset in family["datasets"]:
            direction = dataset.get("direction")
            if direction is None or direction == "":
                direction = "higher-worse"
            score_eligible = dataset.get("scoreEligible", True)

            measures.append(
                {
                    "index": len(measures),
                    "key": f"{family_name}:{dataset['id']}",
                    "family": family_name,
                    "id": dataset["id"],
                    "title": dataset["title"],
                    "unit": dataset["unit"],
                    "period": dataset["period"],
                    "direction": direction if score_eligible else None,
                    "scoreEligible": score_eligible,
                    "notApplicableMeans": dataset.get("notApplicableMeans") or None,
                    "sex": dataset.get("sex") or None,
                    "sourceUrl": dataset.get("sourceUrl") or family_source_url or "",
                    "citation": dataset.get("citation") or family_citation or "",
                    "note": dataset.get("note") or "",
                    "familyNote": "" if family_name == "places" and not score_eligible else family_note,
                    "connecticutGap": dataset.get("connecticutGap"),
                }
            )
            layer_files.append(dataset["file"])

    if not measures or len({row["key"] for row in measures}) != len(measures):
        raise SystemExit("Expected a nonempty set of uniquely keyed measures")

    out_dir = repo_root / "mcp" / "src" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    with (out_dir / "counties.json").open("w", encoding="utf-8") as f:
        json.dump(
            county_rows,
            f,
            ensure_ascii=False,
            separators=(",", ":"),
            indent=None,
        )

    measures_payload = {
        "version": manifest["version"],
        "countyCount": COUNTY_COUNT,
        "statusCodes": STATUS_CODES,
        "population": {"source": POPULATION_SOURCE, "from": "traffic:deaths-2019-2023",
                       "connecticut": connecticut["sources"]["population.dat"]["url"]},
        "geographyVersion": connecticut["version"],
        "retiredConnecticut": connecticut["retired"],
        "measures": measures,
    }

    values = array("d")
    statuses = bytearray()
    available_count = 0
    nan = float("nan")

    active_ids = {row["fips"] for row in county_rows}
    for measure, layer_file in zip(measures, layer_files):
        layer = load_json(layers_dir / layer_file)
        records = layer["records"]
        if set(records) != active_ids:
            raise SystemExit(f"{layer_file} does not match the active geography")
        if measure["key"] == "broadband:units-without-100-20":
            # Same order as the packed values. This is the denominator, never a score.
            units = [records[row["fips"]].get("serviceableUnits") for row in county_rows]
            for row, count in zip(county_rows, units):
                if records[row["fips"]]["status"] == "available":
                    assert type(count) is int and count > 0
                else:
                    assert count is None
            measure["serviceableUnits"] = units
        fields = {
            "community:median-household-income": ["moe"],
            "community:housing-units": ["moe"],
            "food:grocery-stores-per-1000": ["storeCount"],
            "food:low-income-low-access": ["tractResidents", "population2020"],
            "food:snap-stores-per-1000": ["storeCount"],
            "community:housing-vacancy": ["moe", "numerator", "denominator"],
            "community:poverty-rate": ["moe", "numerator", "denominator"],
            "community:median-property-tax": ["moe"],
            "community:property-tax-share": ["medianTax", "medianHomeValue"],
        }.get(measure["key"])
        if measure["family"] == "places" and not measure["scoreEligible"]:
            fields = ["low", "high", "crude", "crudeLow", "crudeHigh"]
        if fields:
            measure["details"] = {field: [records[row["fips"]].get(field) for row in county_rows]
                                  for field in fields}
        if measure["family"] == "food" or fields:
            measure["reasons"] = {k: v["reason"] for k, v in records.items() if v.get("reason")}
        reasons = {fips: records[fips]["reason"] for fips in connecticut["population"]
                   if records[fips]["status"] != "available" and records[fips].get("reason")}
        if reasons and not measure["connecticutGap"]:
            measure["connecticutReasons"] = reasons

        for county in county_rows:
            fips = county["fips"]
            record = records[fips]

            status = record.get("status")

            if status == "available":
                value = record.get("value")
                if is_finite_number(value):
                    values.append(value)
                    statuses.append(STATUS_TO_CODE["available"])
                    available_count += 1
                else:
                    values.append(nan)
                    statuses.append(STATUS_TO_CODE["unavailable"])
                continue

            if status not in STATUS_TO_CODE:
                raise SystemExit(
                    f"Unknown status {status!r} in layer {layer_file} for county {fips}"
                )

            values.append(nan)
            statuses.append(STATUS_TO_CODE[status])

    if sys.byteorder == "big":
        values.byteswap()

    with (out_dir / "measures.json").open("w", encoding="utf-8") as f:
        json.dump(measures_payload, f, ensure_ascii=False, separators=(",", ":"))

    with (out_dir / "values.bin").open("wb") as f:
        f.write(values.tobytes())

    with (out_dir / "status.bin").open("wb") as f:
        f.write(statuses)

    print(
        f"Packed {len(measures)} measures x {len(county_rows)} counties "
        f"({available_count} available) to mcp/src/data"
    )


if __name__ == "__main__":
    main()
