"""Rebuild Connecticut's three climate normals from NOAA's scaled daily grids."""
import argparse
import calendar
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import numpy as np
import shapefile
import shapely
from shapely.geometry import shape
from shapely.ops import unary_union

ARCHIVE = "https://www.ncei.noaa.gov/thredds/dodsC/nclimgrid-daily"
COUNTY_ARCHIVE = "https://noaa-nclimgrid-daily-pds.s3.amazonaws.com/access/averages"
GRID_SHAPE = (28, 54)
TIME_ORIGIN = date(1800, 1, 1)
YEARS = range(1991, 2021)
METRICS = {
    "hot-days-95f": ("tmax", np.greater_equal, 35.0),
    "warm-nights-70f": ("tmin", np.greater_equal, (70 - 32) * 5 / 9),
    "freezing-days-32f": ("tmin", np.less_equal, 0.0),
}
REGION_NOTE = " Connecticut uses the same daily grid, averaged over the 2023 planning regions."


def subset_url(year, month):
    days = calendar.monthrange(year, month)[1]
    indices = f"[0:1:{days - 1}][393:1:420][1217:1:1270]"
    query = quote(f"tmax{indices},tmin{indices}", safe=":,")
    return f"{ARCHIVE}/{year}/ncdd-{year}{month:02d}-grd-scaled.nc.ascii?{query}"


def fetch(source):
    county = source / "county-tmin"
    county.mkdir(parents=True, exist_ok=True)
    files = []
    for year in YEARS:
        for month in range(1, 13):
            stamp = f"{year}{month:02d}"
            files.append((source / f"{stamp}.ascii", subset_url(year, month)))
            name = f"tmin-{stamp}-cty-scaled.csv"
            files.append((county / name, f"{COUNTY_ARCHIVE}/{year}/{name}"))

    def download(item):
        path, url = item
        if path.exists() and path.stat().st_size:
            return
        with urlopen(url, timeout=60) as response:
            data = response.read()
        temporary = path.with_suffix(".part")
        temporary.write_bytes(data)
        temporary.replace(path)

    with ThreadPoolExecutor(max_workers=4) as requests:
        for _ in requests.map(download, files):
            pass


def read_month(path, year, month):
    contents = path.read_bytes()
    _, body = contents.decode("ascii").split("---------------------------------------------", maxsplit=1)
    nlat, nlon = GRID_SHAPE
    days = calendar.monthrange(year, month)[1]
    expected_dates = np.arange(days) + (date(year, month, 1) - TIME_ORIGIN).days
    arrays, axes = {}, {}
    for variable in ("tmax", "tmin"):
        for axis, length in (("time", days), ("lat", nlat), ("lon", nlon)):
            series, = re.findall(rf"\n{variable}\.{axis}\[{length}\]\n([^\n]+)", body)
            values = np.fromstring(series, sep=",")
            assert values.size == length, (path.name, variable, axis)
            if axis in axes:
                assert np.array_equal(values, axes[axis]), (path.name, variable, axis)
            axes[axis] = values
        start = f"{variable}.{variable}[{days}][{nlat}][{nlon}]\n"
        rows = body.split(start, maxsplit=1)[1].split(f"{variable}.time", maxsplit=1)[0].strip().splitlines()
        data = np.empty((days, nlat, nlon))
        assert len(rows) == days * nlat, (path.name, variable)
        for index, row in enumerate(rows):
            day, latitude_index = divmod(index, nlat)
            prefix, values = row.split(",", 1)
            assert prefix == f"[{day}][{latitude_index}]", (path.name, variable, prefix)
            numbers = np.fromstring(values, sep=",")
            assert len(numbers) == nlon, (path.name, variable, prefix)
            data[day, latitude_index] = numbers
        arrays[variable] = data
    assert np.array_equal(axes["time"], expected_dates), path.name
    return arrays, axes["lon"], axes["lat"], hashlib.sha256(contents).hexdigest()


def county_shapes(path):
    towns = defaultdict(list)
    with shapefile.Reader(str(path)) as reader:
        for row in reader.iterShapeRecords(fields=["COUNTYFP"]):
            towns["09" + row.record["COUNTYFP"]].append(shape(row.shape.__geo_interface__))
    assert len(towns) == 8
    return {code: unary_union(parts) for code, parts in towns.items()}


def spatial_weights(shapes, lon, lat, valid_land):
    assert np.allclose(np.diff(lon), 1 / 24, rtol=0, atol=1e-5)
    assert np.allclose(np.diff(lat), 1 / 24, rtol=0, atol=1e-5)
    x, y = np.meshgrid(lon, lat)
    points = shapely.points(x, y)
    latitude_weights = np.cos(np.radians(y))
    result = {}
    seen = np.zeros(GRID_SHAPE, dtype=bool)
    for code, polygon in sorted(shapes.items()):
        mask = shapely.covers(polygon, points) & valid_land
        assert mask.any() and not (mask & seen).any(), code
        seen |= mask
        result[code] = (mask, latitude_weights[mask])
    return result


def county_reference(path, days):
    with path.open(newline="", encoding="utf-8") as file:
        values = {"09" + row[1][-3:]: np.array(row[6:6 + days], dtype=float)
                  for row in csv.reader(file) if row[1].startswith("06")}
    assert len(values) == 8, path.name
    return values


def rebuild_climate(source, regions, old_towns):
    baseline = json.loads((Path(__file__).resolve().parents[1] / "dist/data/climate.json").read_text(encoding="utf-8"))
    official = {dataset["id"]: dataset["records"] for dataset in baseline["datasets"]}
    legacy = county_shapes(old_towns)
    planning_regions = {code: row[1] for code, row in regions.items()}
    counts = {metric: Counter() for metric in METRICS}
    fingerprints = []
    max_delta = 0.0
    comparisons = 0
    grid = None

    for year in YEARS:
        for month in range(1, 13):
            stamp = f"{year}{month:02d}"
            arrays, lon, lat, digest = read_month(source / f"{stamp}.ascii", year, month)
            fingerprints.append(f"{stamp}.ascii:{digest}\n")
            land = np.isfinite(arrays["tmin"][0])
            for array in arrays.values():
                assert np.all(np.isfinite(array) == land), stamp
                assert np.all(np.abs(array[:, land]) < 60), stamp
            assert np.all(arrays["tmin"][:, land] <= arrays["tmax"][:, land]), stamp
            if grid is None:
                grid = (lon, lat, land)
                weights = spatial_weights(legacy, lon, lat, land) | spatial_weights(planning_regions, lon, lat, land)
            else:
                assert all(np.array_equal(a, b) for a, b in zip(grid, (lon, lat, land))), stamp
            days = calendar.monthrange(year, month)[1]
            county_tmin = county_reference(source / "county-tmin" / f"tmin-{stamp}-cty-scaled.csv", days)
            for code, (mask, cell_weights) in weights.items():
                # NOAA's county CSV rounds daily area averages to 0.01°C.
                daily = {
                    variable: np.average(array[:, mask], weights=cell_weights, axis=1).round(2)
                    for variable, array in arrays.items()
                }
                if code in legacy:
                    max_delta = max(max_delta, float(np.max(np.abs(daily["tmin"] - county_tmin[code]))))
                    comparisons += days
                for metric, (variable, check, threshold) in METRICS.items():
                    counts[metric][code] += int(np.count_nonzero(check(daily[variable], threshold)))

    assert max_delta <= 0.02001, f"NOAA county daily minimum-temperature delta {max_delta}°C"
    records = {}
    baseline_delta = {}
    for metric, area_counts in counts.items():
        observed = {code: round(count / len(YEARS), 1) for code, count in area_counts.items()}
        applicable = [code for code in legacy if official[metric][code]["status"] == "available"]
        assert len(applicable) == 8, metric
        delta = max(abs(observed[code] - official[metric][code]["value"]) for code in applicable)
        assert delta <= 0.10001, (metric, delta)
        baseline_delta[metric] = round(delta, 1)
        records[metric] = {
            code: {"status": "available", "value": observed[code]} for code in sorted(regions)
        }
    audit = {
        "sourceUrl": ARCHIVE,
        "exampleSubset": subset_url(1991, 1),
        "months": len(fingerprints),
        "days": (date(2021, 1, 1) - date(1991, 1, 1)).days,
        "sha256": hashlib.sha256("".join(fingerprints).encode()).hexdigest(),
        "gridPoints": {code: int(weights[code][0].sum()) for code in sorted(regions)},
        "countyDailyTminComparisons": comparisons,
        "maxCountyDailyTminDeltaCelsius": round(max_delta, 2),
        "maxCountyNormalDeltaDaysPerYear": baseline_delta,
    }
    return records, audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download the NOAA inputs for Connecticut's climate rebuild.")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] / "work/connecticut/climate")
    fetch(parser.parse_args().source)
