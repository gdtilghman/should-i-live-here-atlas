import test from 'node:test';
import assert from 'node:assert/strict';
import { loadData } from '../src/data.js';
import { CAUTIONS } from '../src/rank.js';
import { createHandlers, TOOL_NAMES } from '../src/tools.js';
import { packedInput, layer, skip } from './helpers.mjs';

const db = skip ? null : loadData(packedInput());
function handlers() {
  const logged = [];
  const h = createHandlers(db, { logMissing: async terms => { logged.push(...terms); return terms.length; } });
  return { h, logged };
}

test('the six tools exist, read-only', { skip }, () => {
  assert.deepEqual(TOOL_NAMES, ['list_measures', 'find_measure', 'get_county', 'compare_counties', 'rank_counties', 'request_measure']);
  const { h } = handlers();
  assert.deepEqual(Object.keys(h), TOOL_NAMES);
});

test('list_measures', { skip }, async () => {
  const { h } = handlers();
  const all = await h.list_measures({});
  assert.equal(all.count, 92);
  assert.equal(all.measures.length, 92);
  const crime = await h.list_measures({ filter: 'crime' });
  assert.equal(crime.count, 2);
});

test('find_measure logs only what the atlas lacks', { skip }, async () => {
  const { h, logged } = handlers();
  const r = await h.find_measure({ terms: ['internet', 'best schools', 'cost of living'] });
  assert.deepEqual(r.not_available, ['best schools']);
  assert.equal(r.note, 'The atlas has no data for: best schools. The request was counted, so the owner can consider adding it. No personal data was stored.');
  assert.deepEqual(logged, ['best schools']);
  assert.ok(r.cautions.includes(CAUTIONS.proxy));
  const none = await h.find_measure({ terms: ['internet'] });
  assert.equal(none.note, undefined);
  assert.equal(logged.length, 1, 'a full match logs nothing');
});

test('food and unit-based broadband are discoverable and preserve point values', { skip }, async () => {
  const { h } = handlers();
  const result = await h.find_measure({ terms: ['food access', 'broadband units', 'broadband'] });
  assert.deepEqual(result.matches.map(row => row.keys), [
    ['food:without-vehicle-over-one-road-mile'], ['broadband:units-without-100-20'], ['broadband:without-100-20'],
  ]);
  const comparison = await h.compare_counties({
    counties: ['06037', '36103'],
    measures: ['food:without-vehicle-over-one-road-mile', 'broadband:units-without-100-20'],
  });
  assert.equal(comparison.rows[0].values[0].status, 'available');
  assert.equal(comparison.rows[0].values[1].value, null);
  assert.equal(comparison.rows[1].values[0].value, 3.1356857);
});

test('get_county returns values with status, never invented', { skip }, async () => {
  const { h } = handlers();
  const r = await h.get_county({ county: 'Los Angeles, CA' });
  assert.deepEqual(r.county, { fips: '06037', name: 'Los Angeles County', state: 'California', population: 9848406 });
  assert.equal(r.values.length, 92);
  const crime = r.values.find(v => v.key === 'crime:violent-crime');
  const ref = layer('crime:violent-crime').records['06037'];
  assert.equal(crime.status, ref.status);
  assert.equal(crime.value, ref.status === 'available' ? ref.value : null);
  for (const v of r.values) {
    const fields = ['key', 'label', 'percentile', 'period', 'status', 'unit', 'value'];
    if (v.key === 'broadband:units-without-100-20') fields.push('serviceableUnits');
    if (v.key.startsWith('places:') && !db.measure(v.key).scoreEligible) fields.push('low', 'high', 'crude', 'crudeLow', 'crudeHigh');
    if (v.key.endsWith('stores-per-1000')) fields.push('storeCount');
    if (v.key === 'food:low-income-low-access') fields.push('tractResidents', 'population2020');
    if (v.key === 'community:property-tax-share') fields.push('medianHomeValue', 'medianTax');
    if (['community:housing-vacancy', 'community:poverty-rate'].includes(v.key)) fields.push('numerator', 'denominator', 'moe');
    if (['community:housing-units', 'community:median-household-income', 'community:median-property-tax'].includes(v.key)) fields.push('moe');
    assert.deepEqual(Object.keys(v).sort(), fields.sort());
    if (v.status !== 'available') { assert.equal(v.value, null); assert.equal(v.percentile, null); }
  }
  assert.deepEqual(r.cautions, [CAUTIONS.county, CAUTIONS.places, CAUTIONS.taxShare, CAUTIONS.site]);
  const two = await h.get_county({ county: 'Baltimore, MD' });
  assert.match(two.error, /More than one county matches/);
  assert.equal(two.choices.length, 2);
  const none = await h.get_county({ county: 'Atlantis, Ohio' });
  assert.match(none.error, /No county or planning region matches "Atlantis, Ohio"/);
});

test('compare_counties sets counties side by side', { skip }, async () => {
  const { h } = handlers();
  const r = await h.compare_counties({ counties: ['06037', 'Cook, IL'], measures: ['cancer:001', 'crime:violent-crime'] });
  assert.deepEqual(r.counties.map(c => c.fips), ['06037', '17031']);
  assert.equal(r.rows.length, 2);
  assert.deepEqual(r.rows[0].values.map(v => v.fips), ['06037', '17031']);
  assert.deepEqual(Object.keys(r.rows[0].values[0]).sort(), ['fips', 'percentile', 'status', 'value']);
  assert.ok(r.cautions.some(c => c.startsWith('The FBI advises against ranking')));
  assert.match((await h.compare_counties({ counties: ['06037'], measures: ['cancer:001'] })).error, /2 to 10 counties/);
  assert.match((await h.compare_counties({ counties: ['06037', '17031'], measures: ['nope'] })).error, /Unknown measure: nope/);
});

test('rank_counties answers the example query', { skip }, async () => {
  const { h } = handlers();
  const r = await h.rank_counties({ measures: [
    { key: 'broadband:without-100-20' }, { key: 'cancer:001' }, { key: 'crime:violent-crime' },
    { key: 'crime:property-crime' }, { key: 'community:median-rent' },
  ], count: 5 });
  assert.equal(r.results.length, 5);
  assert.equal(r.measures.length, 5);
  assert.deepEqual(Object.keys(r.measures[0]).sort(), ['citation', 'connecticutGap', 'direction', 'key', 'label', 'note', 'period', 'sourceUrl', 'unit'].sort());
  assert.ok(r.cautions.includes(CAUTIONS.proxy));
  assert.equal(r.scoreNote, 'concernScore runs from 0 to 100. Lower means less of what you asked to avoid. Rank 1 has the lowest score. sharedBy counts the compared counties with exactly the same score.');
  const bad = await h.rank_counties({ measures: [{ key: 'schools:best' }] });
  assert.match(bad.error, /Unknown measure: schools:best/);
});

test('request_measure counts a missing layer', { skip }, async () => {
  const { h, logged } = handlers();
  const r = await h.request_measure({ measure: 'School quality' });
  assert.deepEqual(r, { recorded: true, measure: 'school quality' });
  assert.deepEqual(logged, ['school quality']);
  assert.match((await h.request_measure({ measure: '   ' })).error, /Name the measure/);
});

test('Connecticut regions, retired lookups, data gaps and ranking', { skip }, async () => {
  const { h } = handlers();
  const region = await h.get_county({ county: 'Capitol, CT' });
  assert.equal(region.county.name, 'Capitol Planning Region');
  assert.equal(region.county.fips, '09110');
  assert.equal(region.county.population, 969029);
  assert.equal(region.values.length, 92);
  const measures = new Map(region.values.map(row => [row.key, row]));
  assert.equal(measures.get('employment:unemployment-rate').value, 4.1);
  assert.equal(measures.get('cancer:001').value, null);
  assert.match(measures.get('cancer:001').reason, /former counties/);

  for (const county of ['Fairfield County, Connecticut', '09001']) {
    const retired = await h.get_county({ county });
    assert.equal(retired.code, 'retired_geography');
    assert.deepEqual(retired.choices.map(row => row.fips), ['09120', '09140', '09190']);
  }

  const comparison = await h.compare_counties({
    counties: ['09110', 'Greater Bridgeport Planning Region, Connecticut'],
    measures: ['community:owner-cost-burden', 'traffic:deaths-2019-2023', 'cancer:001', 'climate:warm-nights-70f'],
  });
  assert.equal(comparison.rows[0].values[0].status, 'available');
  assert.equal(comparison.rows[1].values[0].value, 8.7);
  assert.equal(comparison.rows[1].values[1].value, 6.6);
  assert.match(comparison.rows[2].values[1].reason, /former counties/);
  assert.equal(comparison.rows[3].values[1].value, 6.4);
  const disasters = await h.compare_counties({
    counties: ['09110', '09120'], measures: ['disasters:hazard-flood', 'disasters:declarations'],
  });
  assert.equal(disasters.rows[0].values[0].value, 0);
  assert.match(disasters.rows[1].values[0].reason, /covered only part/);
  assert.equal(disasters.rows[1].values[1].value, 11);

  const ranked = await h.rank_counties({
    state: 'CT', measures: [{ key: 'employment:unemployment-rate' }], min_population: 100000,
  });
  assert.equal(ranked.total, 8);
  assert.equal(ranked.compared, 8);
  assert.equal(ranked.leftOut.population.unknown, 0);
  const missing = await h.rank_counties({state: 'CT', measures: [{ key: 'cancer:001' }]});
  assert.equal(missing.total, 9);
  assert.equal(missing.leftOut.missing, 9);
  assert.match(missing.measures[0].connecticutGap, /former counties/);
});

test('lookup distinguishes access, FCC units and absent measures', { skip }, async () => {
  const { h, logged } = handlers();
  const food = 'food:without-vehicle-over-one-road-mile';
  const units = 'broadband:units-without-100-20';
  for (const [filter, key] of [
    ['SNAP   retailer access', food], ['snap retailer access', food],
    ['residential serviceable units', units], ['residential broadband serviceable locations', units],
  ]) {
    const result = await h.find_measure({ terms: [filter] });
    assert.deepEqual(result.matches[0].keys, [key]);
    assert.equal(result.matches[0].proxy, filter.endsWith('locations'));
    const listed = (await h.list_measures({ filter })).measures.map(m => m.key);
    // The broader catalog search also matches the tract measure by title.
    assert.deepEqual(listed, key === food ? [food, 'food:low-income-low-access'] : [key]);
  }
  assert.deepEqual(logged, []);
  const missing = ['grocery prices', 'child hunger', 'vacant homes for sale'];
  assert.deepEqual((await h.find_measure({ terms: missing })).not_available, missing);
  assert.deepEqual(logged, missing);
  const comparison = await h.compare_counties({ counties: ['09110', '06037', '36103'], measures: [food, units] });
  assert.equal(comparison.rows[0].values[0].value, 1.519288);
  assert.match(comparison.rows[0].values[2].reason, /missing for at least one occupied tract/);
  assert.equal(comparison.rows[1].values[0].value, null);
  assert.equal(comparison.rows[1].values[0].serviceableUnits, undefined);
  assert.equal(comparison.rows[1].values[1].serviceableUnits, 4061791);
  assert.ok(comparison.cautions.some(c => c.includes('serviceableUnits')));
  const county = await h.get_county({ county: '01001' });
  assert.equal(county.values.find(m => m.key === units).serviceableUnits, 27939);
  const rank = await h.rank_counties({ state: 'CT', measures: [{ key: food }] });
  assert.equal(rank.compared, 9);
  const places = await h.find_measure({ terms: ['asthma'] });
  assert.ok(places.cautions.some(c => c.includes('CDC PLACES')));
});

test('food, income and housing comparisons preserve gaps, uncertainty and ranking limits', { skip }, async () => {
  const { h, logged } = handlers();
  const fields = [
    ['food:grocery-stores-per-1000', 2201, ['grocery', 'grocery stores']],
    ['food:low-grocery-access', 3099, ['grocery access', 'nearest supermarket']],
    ['food:low-income-low-access', 3108, ['food deserts', 'low income low access']],
    ['places:food-insecurity', 2263, ['food insecurity', 'adult food insecurity']],
    ['community:median-household-income', 3107, ['income', 'median household income']],
    ['community:housing-units', 3108, ['residential units', 'housing units']],
  ];
  const catalog = (await h.list_measures({})).measures;
  for (const [key, count, terms] of fields) {
    const match = await h.find_measure({ terms });
    assert.deepEqual(match.not_available, []);
    assert.deepEqual(match.matches.map(m => m.keys), [[key], [key]]);
    for (const m of match.matches) assert.equal(m.proxy, ['food deserts', 'nearest supermarket'].includes(m.term));
    assert.equal(catalog.find(m => m.key === key).available, count);
    assert.match((await h.rank_counties({ measures: [{ key }] })).error, /without a ranking/);
  }
  assert.deepEqual(logged, []);
  const { rows } = await h.compare_counties({
    counties: ['06037', '09110', '48201', '35011'], measures: fields.map(([key]) => key),
  });
  assert.ok(rows.every(r => r.values.every(v => v.percentile === null)));
  const [stores, distance, tracts, adults, income, units] = rows.map(r => r.values);
  assert.equal(stores[0].storeCount, 1908);
  assert.equal(stores[3].value, null);
  assert.match(distance[1].reason, /former Connecticut counties/);
  assert.equal(tracts[1].tractResidents, 35244);
  assert.equal(tracts[1].population2020, 976248);
  assert.deepEqual([adults[0].low, adults[0].value, adults[0].high, adults[0].crude], [17.4, 21, 24.6, 20.7]);
  assert.equal(adults[2].value, null);
  assert.match(adults[2].reason, /optional/);
  assert.equal(income[1].value, 93394);
  assert.equal(income[1].moe, 1372);
  assert.equal(income[3].value, null);
  assert.equal(units[0].value, 3650466);
  assert.equal(units[0].moe, 972);
});

test('seven topics expose eight comparison measures with source-specific details', { skip }, async () => {
  const { h, logged } = handlers();
  const cases = [
    ['SNAP store density', 'food:snap-stores-per-1000', 3079, 0.633611381],
    ['housing insecurity', 'places:housing-insecurity', 2263, 17.7],
    ['lack of reliable transportation', 'places:unreliable-transportation', 2263, 10.3],
    ['utility shutoff threats', 'places:utility-shutoff-threat', 2263, 7.8],
    ['housing vacancy rate', 'community:housing-vacancy', 3108, 6.410606],
    ['poverty rate', 'community:poverty-rate', 3108, 13.735929],
    ['median property taxes', 'community:median-property-tax', 3085, 5675],
    ['property tax rate', 'community:property-tax-share', 3083, 0.680292],
  ];
  const measures = cases.map(c => c[1]);
  const catalog = (await h.list_measures({})).measures;
  const lookup = await h.find_measure({ terms: [...cases.map(c => c[0]), 'property taxes'] });
  assert.deepEqual(logged, []);
  assert.deepEqual(lookup.matches.at(-1).keys, measures.slice(-2));
  const { rows } = await h.compare_counties({ counties: ['06037', '09110', '48201', '34003', '13239', '06003'], measures });
  for (const [i, [, key, count, value]] of cases.entries()) {
    assert.deepEqual(lookup.matches[i].keys, [key]);
    assert.equal(lookup.matches[i].proxy, i === 7);
    const entry = catalog.find(m => m.key === key);
    assert.equal(entry.available, count);
    assert.equal(entry.scoreEligible, false);
    assert.match((await h.rank_counties({ measures: [{ key }] })).error, /without a ranking/);
    assert.equal(rows[i].values[0].value, value);
    assert.ok(rows[i].values.every(v => v.percentile === null));
  }
  const [stores, housing, transport, utility, vacancy, poverty, bill, share] = rows.map(r => r.values);
  assert.equal(stores[0].storeCount, 6296);
  assert.match(stores[1].reason, /former counties/);
  assert.equal(stores[5].value, null);
  for (const needs of [housing, transport, utility]) {
    assert.ok(needs[0].low <= needs[0].value && needs[0].value <= needs[0].high);
    assert.match(needs[2].reason, /optional/);
  }
  assert.equal(vacancy[0].numerator, 234017);
  assert.equal(poverty[0].denominator, 9656697);
  assert.equal(bill[0].moe, 32);
  assert.equal(share[0].medianHomeValue, 834200);
  assert.equal(share[0].medianTax, bill[0].value);
  for (const tax of [bill, share]) {
    assert.equal(tax[3].value, null);
    assert.match(tax[3].reason, /10,000/);
    assert.equal(tax[4].status, 'suppressed');
  }
});
