'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const read = id => require('../dist/data/atlas-ct-2023/layers/' + id + '.json').records;

test('the tax share always uses two published medians for the same geography', () => {
  const bills = read('community-median-property-tax');
  const homes = read('community-median-home-value');
  const shares = read('community-property-tax-share');
  for (const [id, row] of Object.entries(shares)) {
    const [bill, home] = [bills[id].value, homes[id].value];
    if (bill === null || home === null) {
      assert.equal(row.value, null);
      assert.ok(row.reason);
    } else {
      assert.equal(row.medianTax, bill);
      assert.equal(row.medianHomeValue, home);
      assert.ok(Math.abs(row.value - 100 * bill / home) < 0.00000051);
    }
  }
  assert.equal(Object.values(bills).filter(r => r.status === 'suppressed').length, 4);
  assert.equal(Object.values(bills).filter(r => r.status === 'unavailable').length, 19);
});

test('vacancy and poverty respect denominators and margins', () => {
  const units = read('community-housing-units');
  for (const id of ['housing-vacancy', 'poverty-rate']) {
    for (const [code, row] of Object.entries(read('community-' + id))) {
      assert.ok(row.numerator >= 0 && row.numerator <= row.denominator);
      assert.ok(row.moe >= 0 && Number.isFinite(row.moe));
      assert.ok(Math.abs(row.value - 100 * row.numerator / row.denominator) < 0.00000051);
      if (id === 'housing-vacancy') assert.equal(row.denominator, units[code].value);
    }
  }
});
