#!/usr/bin/env python3
"""Build a compact national EPA TRI index for the releases timeline."""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
STATES = run_path(str(ROOT / 'scripts' / 'prepare-tri.py'))['STATES']
UNITS = {'Pounds': 'lb', 'Grams': 'g'}
CSV_URL = 'https://data.epa.gov/efservice/downloads/tri/mv_tri_basic_download/{}_US/csv'
COLUMNS = (
    '1. YEAR', '2. TRIFD', '4. FACILITY NAME', '8. ST', '12. LATITUDE',
    '13. LONGITUDE', '36. DOC_CTRL_NUM', '37. CHEMICAL',
    '39. TRI CHEMICAL/COMPOUND ID', '49. FORM TYPE', '50. UNIT OF MEASURE',
    '65. ON-SITE RELEASE TOTAL',
)


def prepare(path, year, expected_hash):
    with path.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    if digest != expected_hash:
        raise ValueError(f'{path}: source checksum does not match')

    facilities, chemicals = {}, {}
    seen = set()
    excluded = Counter()
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle, strict=True)
        if not set(COLUMNS).issubset(reader.fieldnames or []):
            raise ValueError(f'{path}: unexpected TRI headers')
        for row in reader:
            row_year, facility, name, state, lat, lon, doc, chemical, code, form, unit, total = (
                row[key].strip() for key in COLUMNS
            )
            if row_year != str(year) or not facility or not doc or doc in seen or form not in ('R', 'A'):
                raise ValueError(f'{path}:{reader.line_num}: invalid reporting identity')
            seen.add(doc)
            if form != 'R' or not total:
                continue
            amount = float(total)
            if not math.isfinite(amount) or amount < 0:
                raise ValueError(f'{path}:{reader.line_num}: invalid on-site amount')
            if not amount:
                continue
            if not (chemical and code and name and unit in UNITS):
                raise ValueError(f'{path}:{reader.line_num}: incomplete positive release')
            if state not in STATES:
                excluded['outside lower 48'] += 1
                continue
            try:
                longitude, latitude = float(lon), float(lat)
            except ValueError:
                excluded['unusable coordinates'] += 1
                continue
            if not (-125 <= longitude <= -66 and 24 <= latitude <= 50):
                excluded['unusable coordinates'] += 1
                continue
            point = [name, STATES[state], longitude, latitude]
            if facilities.setdefault(facility, point) != point:
                raise ValueError(f'{path}:{reader.line_num}: conflicting facility coordinates or identity')
            group = chemicals.setdefault(code, {'labels': Counter(), 'unit': UNITS[unit], 'releases': {}})
            if group['unit'] != UNITS[unit]:
                raise ValueError(f'{path}:{reader.line_num}: inconsistent unit for {code}')
            group['labels'][chemical] += 1
            group['releases'].setdefault(facility, []).append(amount)
    if not chemicals:
        raise ValueError(f'{path}: no mapped positive releases')
    for group in chemicals.values():
        labels = group.pop('labels')
        group['name'] = min(labels, key=lambda label: (-labels[label], label))
        group['aliases'] = sorted(set(labels) - {group['name']})
    return {
        'schemaVersion': 1, 'year': year, 'facilities': facilities, 'chemicals': chemicals,
        'excluded': dict(excluded), 'source': {'url': CSV_URL.format(year), 'sha256': digest},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('year', type=int)
    parser.add_argument('source', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    payload = prepare(args.source, args.year, args.sha256)
    destination = ROOT / 'dist' / 'data' / 'release-timeline' / f'tri-{args.year}.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n', encoding='utf-8')
    temporary.replace(destination)
    print(f'{args.year}: {len(payload["facilities"]):,} facilities, {len(payload["chemicals"]):,} chemicals')


if __name__ == '__main__':
    main()
