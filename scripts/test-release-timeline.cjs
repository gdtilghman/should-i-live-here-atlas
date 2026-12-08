const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const dist = path.join(__dirname, '..', 'dist');
const read = relative => JSON.parse(fs.readFileSync(path.join(dist, relative), 'utf8'));
const local = name => read(`data/release-timeline/${name}.json`);

test('modeled annual rates use active FIPS, complete years and source intervals', () => {
  const atlas = read('data/atlas-ct-2023/counties.geojson');
  const fips = new Set(atlas.features.map(feature => feature.properties.fips));
  const annual = local('annual-incidence');
  assert.deepEqual(annual.years, [2015, 2016, 2017, 2018, 2019]);
  assert.equal(annual.cohort, 'All cancers in women');
  assert.equal(annual.records['09110'], undefined);
  assert.equal(annual.records['09003'], undefined);
  assert.equal(annual.records['48201'][2015][0], 367);
  assert.equal(annual.records['48201'][2019][0], 387);
  assert.equal(Object.values(annual.records).filter(row => annual.years.every(year => row[year])).length, 3093);
  for (const [id, series] of Object.entries(annual.records)) {
    assert.ok(fips.has(id));
    for (const [year, [rate, low, high]] of Object.entries(series)) {
      assert.ok(annual.years.includes(Number(year)));
      assert.ok(Number.isFinite(rate) && low >= 0 && low <= rate && rate <= high);
    }
  }
});

test('TRI years preserve facility IDs, source amounts and original units', () => {
  for (const year of [2014, 2017, 2018, 2020, 2024]) {
    const releases = local(`tri-${year}`);
    assert.equal(releases.year, year);
    assert.match(releases.source.sha256, /^[a-f0-9]{64}$/);
    for (const chemical of Object.values(releases.chemicals)) {
      assert.ok(['lb', 'g'].includes(chemical.unit));
      for (const [facility, amounts] of Object.entries(chemical.releases)) {
        assert.ok(Object.hasOwn(releases.facilities, facility));
        assert.ok(amounts.length && amounts.every(amount => Number.isFinite(amount) && amount > 0));
      }
    }
  }
  const benzene = year => Object.values(local(`tri-${year}`).chemicals).find(group => group.name === 'Benzene');
  assert.deepEqual(benzene(2017).releases['7701WVLRNR971MA'], [5365]);
  assert.deepEqual(benzene(2020).releases['7701WVLRNR971MA'], [2912]);
  assert.equal(benzene(2024).unit, 'lb');
});
