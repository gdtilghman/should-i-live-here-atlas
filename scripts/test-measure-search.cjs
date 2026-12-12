'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { create, SYNONYM_GROUPS } = require('../dist/measure-search.js');
const { families } = require('../dist/data/atlas-ct-2023/layers/manifest.json');
const index = create(families, { community: 'Housing, income & commute' });

test('all manifest measures are selectable by title and by key without county records', () => {
  const all = index.find('');
  const expected = Object.values(families).reduce((n, family) => n + family.datasets.length, 0);
  assert.equal(index.count, expected);
  assert.equal(new Set(all.map(r => r.item.key)).size, expected);
  for (const { item } of all) {
    assert.ok(item.dataset.period && item.dataset.unit);
    assert.equal(index.find(item.title)[0].item.key, item.key, item.title);
    assert.equal(index.find(item.key)[0].item.key, item.key);
  }
});

test('every MCP alias surfaces its targets, including related measures', () => {
  for (const group of SYNONYM_GROUPS) {
    for (const query of group.words) {
      const results = index.find(query);
      for (const key of group.keys) {
        const hit = results.find(r => r.item.key === key);
        assert.ok(hit, query + ' should find ' + key);
        assert.equal(hit.proxy, group.proxy, query);
      }
    }
  }
});

test('the picker distinguishes both views of property tax and handles punctuation and gaps', () => {
  assert.deepEqual(index.find(' Property TAX ').map(r => r.item.key).sort(),
    ['community:median-property-tax', 'community:property-tax-share']);
  assert.equal(index.find('SNAP stores per 1,000')[0].item.key, 'food:snap-stores-per-1000');
  assert.equal(index.find('property tax rate')[0].proxy, true);
  assert.deepEqual(index.find('zzzzzz'), []);
  assert.equal(create({ missing: null, food: families.food }, {}).count, families.food.datasets.length);
});
