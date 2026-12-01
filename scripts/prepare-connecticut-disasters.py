"""Reconcile county-level FEMA designations with Connecticut planning regions."""
import csv
import hashlib
from collections import defaultdict

NOTE = (
    " Connecticut counts use historical county-level designations. "
    "A declaration counts where all former counties containing towns in a planning region were designated. "
    "Values are unavailable where a declaration covered only part of the region."
)
PARTIAL = (
    "Some declarations covered only part of this planning region under the former county boundaries. "
    "The Atlas has no comparable whole-region count."
)


def rebuild_disasters(path, baseline, retired):
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    measures = baseline["datasets"]
    assert {row["period"] for row in measures} == {"2000–2025"}
    assert {item["sha256"] for row in measures for item in row["sourceFiles"]} == {digest}

    counties_by_region = defaultdict(set)
    for county, row in retired.items():
        for region in row["regions"]:
            counties_by_region[region].add(county)

    hazards = {row["hazardType"]: row["id"] for row in measures if row["id"] != "declarations"}
    by_disaster = defaultdict(set)
    categories = {}
    state_rows = excluded = separate_designations = 0
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if row["state"] != "CT" and row["fipsStateCode"].zfill(2) != "09":
                continue
            assert row["state"] == "CT" and row["fipsStateCode"].zfill(2) == "09"
            if row["declarationType"] != "DR" or not "2000-01-01" <= row["declarationDate"] < "2026-01-01":
                continue
            state_rows += 1
            incident = row["incidentType"]
            if incident not in hazards:
                assert incident == "Biological", incident
                excluded += 1
                continue
            county = "09" + row["fipsCountyCode"].zfill(3)
            if row["tribalRequest"].lower() in {"1", "true"} or county == "09000":
                # The national layer counts county-level designations. This
                # snapshot has separate reservation and tribal-land listings.
                assert any(word in row["designatedArea"] for word in ("Reservation", "Trust Lands"))
                separate_designations += 1
                continue
            assert county in retired and "(County)" in row["designatedArea"], row["designatedArea"]
            number = row["disasterNumber"]
            assert number.isdigit() and categories.setdefault(number, incident) == incident
            by_disaster[number].add(county)

    records = {}
    partial = {}
    for measure in measures:
        identifier = measure["id"]
        events = {number: counties for number, counties in by_disaster.items()
                  if identifier == "declarations" or categories[number] == measure["hazardType"]}
        records[identifier] = {}
        partial[identifier] = {}
        for region, former_counties in sorted(counties_by_region.items()):
            complete = 0
            unresolved = []
            for number, designated in events.items():
                if former_counties <= designated:
                    complete += 1
                elif former_counties & designated:
                    unresolved.append(number)
            record = {
                "status": "unavailable" if unresolved else "available",
                "value": None if unresolved else complete, "low": None, "high": None, "count": None,
            }
            if unresolved:
                record["reason"] = PARTIAL
                partial[identifier][region] = sorted(unresolved)
            records[identifier][region] = record

    audit = {
        "sourceFile": {"url": baseline["sourceUrl"], "sha256": digest},
        "stateRows": state_rows,
        "excludedIncidentRows": excluded,
        "separateDesignations": separate_designations,
        "countiesByRegion": {code: sorted(counties) for code, counties in sorted(counties_by_region.items())},
        "countyDesignationsByDisaster": {number: {"hazardType": categories[number], "counties": sorted(counties)}
                                         for number, counties in sorted(by_disaster.items())},
        "partiallyDesignatedDisasters": partial,
    }
    return records, audit
