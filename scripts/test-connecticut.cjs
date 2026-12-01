'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const data = path.join(__dirname, '../dist/data');
const active = 'atlas-ct-2023';
const read = file => JSON.parse(fs.readFileSync(path.join(data, file), 'utf8'));
const oldManifest = read('layers/manifest.json');
const currentManifest = read(active + '/layers/manifest.json');
const oldGeometry = read('counties.geojson');
const geometry = read(active + '/counties.geojson');
const migration = read(active + '/connecticut.json');
const regions = Array.from({ length: 9 }, (_, i) => `09${i + 11}0`);
const order = values => [...values].sort();

test('Connecticut uses exactly nine official regions and other polygons match the baseline', () => {
  assert.equal(geometry.features.length, 3108);
  assert.equal(new Set(geometry.features.map(f => f.properties.fips)).size, 3108);
  assert.equal(geometry.geographyVersion, currentManifest.geographyVersion);
  assert.equal(migration.version, currentManifest.geographyVersion);
  assert.deepEqual(
    geometry.features.filter(f => f.properties.state !== '09').sort(byId),
    oldGeometry.features.filter(f => f.properties.state !== '09').sort(byId),
  );
  const connecticut = geometry.features.filter(f => f.properties.state === '09');
  assert.deepEqual(order(connecticut.map(f => f.properties.fips)), regions);
  assert.ok(connecticut.every(f => f.properties.name.endsWith(' Planning Region')));
  assert.deepEqual(order(Object.keys(migration.population)), regions);
  assert.equal(Object.values(migration.population).reduce((sum, value) => sum + value, 0), 3598348);
  assert.deepEqual(migration.retired['09001'].regions, ['09120', '09140', '09190']);
});

function byId(a, b) {
  return a.properties.fips.localeCompare(b.properties.fips);
}

test('all 76 active measures match non-Connecticut records and account for all nine regions', () => {
  const ids = order(geometry.features.map(f => f.properties.fips));
  let count = 0, measuresWithRegionData = 0, regionValues = 0;
  const coveredFamilies = new Set();
  assert.deepEqual(Object.keys(currentManifest.families), Object.keys(oldManifest.families));
  for (const [family, details] of Object.entries(currentManifest.families)) {
    assert.deepEqual(details.datasets.map(d => d.id), oldManifest.families[family].datasets.map(d => d.id));
    for (const d of details.datasets) {
      const old = read('layers/' + d.file).records;
      const raw = fs.readFileSync(path.join(data, active, 'layers', d.file));
      assert.equal(createHash('sha256').update(raw).digest('hex'), d.sha256, d.file);
      const { records } = JSON.parse(raw);
      assert.equal(d.recordCount, 3108);
      assert.deepEqual(order(Object.keys(records)), ids);
      for (const id of ids) {
        if (!id.startsWith('09')) {
          assert.deepEqual(records[id], old[id], `${d.file} ${id}`);
          continue;
        }
        const r = records[id];
        if (r.status === 'available') {
          assert.ok(Number.isFinite(r.value), `${d.file} ${id}`);
          regionValues += 1;
        } else {
          assert.equal(r.value, null, `${d.file} ${id}`);
          assert.ok(r.reason, `${d.file} ${id} missing an explanation`);
        }
        if (d.connecticutGap) assert.equal(r.reason, d.connecticutGap);
      }
      if (regions.some(id => records[id].status === 'available')) {
        coveredFamilies.add(family);
        measuresWithRegionData += 1;
      } else {
        assert.ok(d.connecticutGap, d.file);
      }
      count += 1;
    }
  }
  assert.equal(count, 76);
  assert.equal(measuresWithRegionData, 34);
  assert.equal(regionValues, 305);
  assert.deepEqual(order(coveredFamilies), ['community', 'employment', 'hazards', 'healthcare', 'places', 'wildfire']);
});
