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

test('all 84 active measures match non-Connecticut records and account for all nine regions', () => {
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
  assert.equal(count, 84);
  assert.equal(measuresWithRegionData, 60);
  assert.equal(regionValues, 515);
  assert.deepEqual(order(coveredFamilies), ['climate', 'community', 'disasters', 'employment', 'food', 'hazards', 'healthcare', 'places', 'traffic', 'wildfire']);
});

test('regional traffic rates preserve the FARS fatality totals and ACS denominators', () => {
  const { records } = read(active + '/layers/traffic-deaths-2019-2023.json');
  const years = Object.values(migration.trafficReconciliation.years);
  assert.deepEqual(years.map(row => row.deaths), [249, 299, 303, 366, 308]);
  assert.equal(years.reduce((sum, row) => sum + row.crashes, 0), 1426);
  assert.equal(years.reduce((sum, row) => sum + row.deathsByAssignment.coordinates, 0), 1521);
  assert.equal(years.reduce((sum, row) => sum + (row.deathsByAssignment.municipality_boundary_check ?? 0), 0), 3);
  assert.equal(years.reduce((sum, row) => sum + (row.deathsByAssignment.municipality_without_coordinates ?? 0), 0), 1);
  assert.deepEqual(regions.map(id => records[id].deaths), [423, 108, 77, 192, 83, 76, 288, 141, 137]);
  for (const id of regions) {
    const { deaths, population, status, value } = records[id];
    assert.equal(status, 'available', id);
    assert.equal(population, migration.population[id], id);
    assert.equal(deaths, years.reduce((sum, row) => sum + row.deathsByRegion[id], 0), id);
    assert.equal(value, Math.round(deaths / (years.length * population) * 1000000) / 10, id);
  }
});

test('regional climate normals cover all 30 years and reproduce the former county benchmarks', () => {
  const audit = migration.climateReconciliation;
  assert.equal(audit.months, 360);
  assert.equal(audit.days, 10958);
  assert.equal(audit.countyDailyTminComparisons, 8 * audit.days);
  assert.deepEqual(regions.map(id => audit.gridPoints[id]), [176, 22, 70, 68, 96, 130, 60, 99, 91]);
  assert.ok(audit.maxCountyDailyTminDeltaCelsius <= 0.01);
  for (const [measure, examples] of [
    ['hot-days-95f', [1.1, 0.2]], ['warm-nights-70f', [6.4, 0.5]], ['freezing-days-32f', [111.6, 147.1]],
  ]) {
    assert.equal(audit.maxCountyNormalDeltaDaysPerYear[measure], 0);
    const { records } = read(active + '/layers/climate-' + measure + '.json');
    assert.deepEqual([records['09120'].value, records['09160'].value], examples);
  }
});

test('historical disaster designations distinguish confirmed zeros and partial region coverage', () => {
  const audit = migration.disasterReconciliation;
  assert.equal(audit.stateRows, 97);
  assert.equal(audit.excludedIncidentRows, 12);
  assert.equal(audit.separateDesignations, 8);
  assert.equal(Object.keys(audit.countyDesignationsByDisaster).length, 14);
  const counts = {};
  const zeroMeasures = [];
  for (const d of currentManifest.families.disasters.datasets) {
    const { records } = read(active + '/layers/' + d.file);
    const partial = order(regions.filter(id => records[id].status === 'unavailable'));
    assert.deepEqual(partial, order(Object.keys(audit.partiallyDesignatedDisasters[d.id])));
    counts[d.id] = 9 - partial.length;
    if (regions.every(id => records[id].value === 0)) zeroMeasures.push(d.id);
    for (const id of partial) assert.match(records[id].reason, /covered only part/);
  }
  assert.equal(zeroMeasures.length, 12);
  assert.ok(zeroMeasures.includes('hazard-flood'));
  assert.deepEqual(Object.entries(counts).filter(([, n]) => n < 9), [
    ['declarations', 2], ['hazard-hurricane', 4], ['hazard-severe-storm', 2],
    ['hazard-snowstorm', 6], ['hazard-tornado', 7],
  ]);
  const { records } = read(active + '/layers/disasters-declarations.json');
  assert.equal(records['09120'].value, 11);
  assert.equal(records['09170'].value, 12);
  assert.equal(records['09110'].value, null);
  assert.deepEqual(audit.partiallyDesignatedDisasters.declarations['09110'], ['1700', '4087', '4213']);
});
