#!/usr/bin/env python3
"""Join NCI's public annual estimates to the Atlas's active county equivalents."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = 'animated0_f_all_predicted1'
YEARS = range(2015, 2020)


def build(source, digest, atlas):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('NCI source checksum does not match')
    data = json.loads(raw)
    if data.get('error') or data.get('exceededTransferLimit') or not data.get('features'):
        raise ValueError('NCI source download is incomplete')
    records = {}
    seen = set()
    for feature in data['features']:
        row = feature['attributes']
        fips = row['US_County_2023.GEOID']
        cohort = tuple(row[f'{TABLE}.{field}'] for field in ('cancer', 'sex', 'type'))
        if fips in seen or cohort != ('all', 'f', 'predicted1'):
            raise ValueError(f'{fips}: duplicate identity or unexpected NCI cohort')
        seen.add(fips)
        if fips not in atlas:
            continue
        periods = {}
        for year in YEARS:
            values = [row[f'{TABLE}.{field}_{year}'] for field in ('rate', 'lower', 'upper')]
            if values == [None, None, None]:
                continue
            rate, low, high = values
            if not all(type(value) is int for value in values) or not 0 <= low <= rate <= high:
                raise ValueError(f'{fips} {year}: invalid published estimate or interval')
            periods[str(year)] = values
        if periods:
            records[fips] = periods
    if not records:
        raise ValueError('No annual estimates match the Atlas geography')
    return {
        'schemaVersion': 1, 'label': 'NCI modeled estimates', 'cohort': 'All cancers in women',
        'years': list(YEARS), 'records': records,
        'source': {
            'url': 'https://gis.cancer.gov/timeseries/',
            'sha256': digest,
            'table': TABLE,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    geo = json.loads((ROOT / 'dist' / 'data' / 'atlas-ct-2023' / 'counties.geojson').read_text())
    atlas = {feature['properties']['fips'] for feature in geo['features']}
    output = build(args.source, args.sha256, atlas)
    destination = ROOT / 'dist' / 'data' / 'release-timeline' / 'annual-incidence.json'
    temporary = destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(output, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + '\n', encoding='utf-8')
    temporary.replace(destination)
    count = sum(len(periods) == len(YEARS) for periods in output['records'].values())
    print(f'NCI modeled rates: {count:,} Atlas areas with all five years')


if __name__ == '__main__':
    main()
