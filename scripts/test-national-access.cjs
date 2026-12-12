'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const base = path.join(__dirname, '..', 'dist/data/atlas-ct-2023/layers');
const read = name => JSON.parse(fs.readFileSync(path.join(base, name + '.json'), 'utf8'));

test('food access uses occupied homes as the denominator and flags defective source rows', () => {
  const layer = read('food-without-vehicle-over-one-road-mile');
  const records = Object.values(layer.records);
  assert.equal(records.length, 3108);
  assert.equal(layer.unit, '% of occupied housing units');
  assert.equal(records.filter(row => row.status === 'available').length, 3101);
  const regions = Object.keys(layer.records).filter(k => k.startsWith('09')).sort();
  assert.deepEqual(regions.map(k => layer.records[k].estimatedLowAccessHousingUnits),
    [5904, 932, 1640, 3184, 974, 1134, 2479, 2555, 2848]);
  assert.deepEqual(regions.map(k => layer.records[k].occupiedHousingUnits),
    [388603, 117433, 73001, 179597, 38329, 47640, 228309, 113140, 232017]);
  for (const row of records) {
    if (row.status === 'available') {
      assert.ok(Number.isSafeInteger(row.occupiedHousingUnits) && row.occupiedHousingUnits > 0);
      assert.ok(row.estimatedLowAccessHousingUnits >= 0);
      assert.ok(row.estimatedLowAccessHousingUnits <= row.occupiedHousingUnits);
      const calculated = row.estimatedLowAccessHousingUnits / row.occupiedHousingUnits * 100;
      assert.ok(Math.abs(row.value - calculated) <= 0.000000501);
    } else {
      assert.equal(row.value, null);
      assert.ok(row.reason);
    }
  }
  for (const fips of ['29095', '34013', '36081', '36119', '49035', '51135']) {
    assert.match(layer.records[fips].reason, /exceeds the number of occupied housing units/);
  }
  assert.match(layer.records['36103'].reason, /missing for at least one occupied tract/);
});

test('the two broadband layers use separate source values, units and periods', () => {
  const residents = read('broadband-without-100-20');
  const units = read('broadband-units-without-100-20');
  assert.equal(residents.period, 'June 2024');
  assert.equal(residents.unit, '% of residents');
  assert.equal(residents.records['06037'].value, 3.5);
  assert.equal(units.period, 'June 2026');
  assert.equal(units.unit, '% of serviceable units');
  assert.equal(units.records['06037'].value, 3.1356857);
  assert.equal(units.records['06037'].serviceableUnits, 4061791);
  const available = Object.values(units.records).filter(row => row.status === 'available');
  assert.equal(available.length, 3099);
  assert.equal(available.filter(row => row.value === 0).length, 108);
  for (const row of available) {
    assert.ok(Number.isSafeInteger(row.serviceableUnits) && row.serviceableUnits > 0);
    assert.ok(row.sourceAccessPercent >= 0 && row.sourceAccessPercent <= 100);
    assert.ok(Math.abs(row.value + row.sourceAccessPercent - 100) < 1e-9);
  }
});
