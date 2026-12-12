import composite from '../../dist/composite.js';

export const CAUTIONS = Object.freeze({
  county: 'County values describe groups of residents. They are not your personal risk, and they do not tell you where to live.',
  missing: 'Counties with missing data are left out, never scored as low.',
  proxy: 'Median rent and median home value are proxies. They are not a full cost-of-living index.',
  site: 'Check the values at https://shouldilivehere.org/',
  small: 'Some of these counties have fewer than 10,000 residents. Rates in small counties can change a lot from year to year.',
  taxShare: 'The estimate divides median annual property taxes by median home value. It cannot establish a statutory rate or predict a bill for one home.',
  places: 'CDC PLACES uses modeled estimates. CDC advises against ranking overall county health with these measures.',
  population: 'Population: US Census Bureau American Community Survey, 2019-2023 5-year estimates, table B01003.',
});
const SMALL_COUNTY = 10000;

// fips -> county, built once per db.
const countyMaps = new WeakMap();

function countyMap(db) {
  let map = countyMaps.get(db);
  if (!map) {
    map = new Map(db.counties.map(c => [c.fips, c]));
    countyMaps.set(db, map);
  }
  return map;
}

export function crimeCaution(db) {
  const measure = db.listMeasures().find(m => m.key === 'crime:violent-crime');
  const covered = measure ? measure.available : 0;
  return `The FBI advises against ranking places with these data. Crime data cover ${covered.toLocaleString('en-US')} of ${db.countyCount.toLocaleString('en-US')} counties.`;
}

export function tieCaution(count) {
  return `${count.toLocaleString('en-US')} counties share the best score. Within a tie, the order is by FIPS code only.`;
}

export function cautionsFor(db, keys, { small = false, population = false, topTie = 0 } = {}) {
  const cautions = [CAUTIONS.county, CAUTIONS.missing];
  if (keys.some(k => k.startsWith('crime:'))) cautions.push(crimeCaution(db));
  if (keys.includes('community:median-rent') || keys.includes('community:median-home-value')) {
    cautions.push(CAUTIONS.proxy);
  }
  if (keys.includes('broadband:units-without-100-20')) {
    cautions.push('The value is the percentage without reported 100/20 Mbps service. For the FCC unit count, read serviceableUnits in get_county or compare_counties. Units can differ from locations and Census housing units.');
  }
  if (keys.includes('food:without-vehicle-over-one-road-mile')) {
    cautions.push('This estimate counts occupied homes without a vehicle more than one road mile from a SNAP retailer. It does not measure food insecurity or distance from a particular address.');
  }
  if (keys.includes('food:low-grocery-access')) {
    cautions.push('This is a county percentage beyond distance thresholds in 2019. It cannot identify the nearest supermarket or give directions.');
  }
  if (keys.includes('food:low-income-low-access')) {
    cautions.push('The tract measure counts all residents of qualifying tracts. SNAP retailers include stores smaller than supermarkets.');
  }
  if (keys.includes('food:grocery-stores-per-1000')) {
    cautions.push('The rate uses 2020 grocery stores. Missing counts can reflect suppression. They do not indicate zero stores.');
  }
  if (keys.includes('community:housing-units') || keys.includes('community:median-household-income')) {
    cautions.push('Census estimates include a 90% margin of error in moe. Housing units include occupied and vacant homes.');
  }
  if (keys.includes('food:snap-stores-per-1000')) {
    cautions.push('USDA counts authorized SNAP retailers in 2023, including smaller shops. Store density cannot measure travel distance or current openings.');
  }
  if (keys.includes('community:housing-vacancy')) {
    cautions.push('Vacant units include seasonal homes. Availability for sale or rent cannot be inferred.');
  }
  if (keys.some(k => ['community:housing-vacancy', 'community:poverty-rate'].includes(k))) {
    cautions.push('These shares use Census counts. The approximate 90% margin of error (moe) is in percentage points.');
  }
  if (keys.includes('community:median-property-tax')) {
    cautions.push('The annual bill covers owner-occupied homes. The 90% margin of error (moe) is in dollars. Open-ended estimates have only a bound in the reason.');
  }
  if (keys.includes('community:property-tax-share')) {
    cautions.push(CAUTIONS.taxShare);
  }
  if (keys.includes('places:utility-shutoff-threat')) {
    cautions.push('These adults reported a threat of a utility shutoff. Service may have continued.');
  }
  if (keys.some(k => ['places:housing-insecurity', 'places:unreliable-transportation', 'places:utility-shutoff-threat'].includes(k))) {
    cautions.push('The optional 2023 survey module covers 37 states. Values are modeled, age-adjusted percentages with 95% confidence limits.');
  }
  if (keys.includes('places:food-insecurity')) {
    cautions.push('Adult food insecurity covers 37 states. Values are age-adjusted percentages with 95% confidence limits. Missing estimates are unavailable.');
  }
  if (keys.some(k => k.startsWith('places:'))) {
    cautions.push(CAUTIONS.places);
  }
  if (small) cautions.push(CAUTIONS.small);
  if (population) cautions.push(CAUTIONS.population);
  if (topTie > 1) cautions.push(tieCaution(topTie));
  cautions.push(CAUTIONS.site);
  return cautions;
}

const isFiniteNumber = x => typeof x === 'number' && Number.isFinite(x);

export function rankCounties(db, { measures, state, count, min_population: minPopulation } = {}) {
  if (!Array.isArray(measures) || measures.length < 1 || measures.length > 10) {
    throw new Error('Give 1 to 10 measures.');
  }

  const keys = measures.map(m => m.key);
  if (new Set(keys).size !== keys.length) throw new Error('Each measure may appear once.');

  for (const key of keys) {
    const measure = db.measure(key);
    if (measure === null) throw new Error(`Unknown measure: ${key}`);
    if (measure.scoreEligible === false) throw new Error(`This measure is for comparison without a ranking: ${key}`);
  }

  for (const m of measures) {
    if (m.weight !== undefined && (!isFiniteNumber(m.weight) || m.weight < 0)) {
      throw new Error('Weights must be 0 or more.');
    }
  }

  if (count !== undefined && (!Number.isInteger(count) || count < 1 || count > 25)) {
    throw new Error('count must be 1 to 25.');
  }

  if (minPopulation !== undefined && (!Number.isInteger(minPopulation) || minPopulation < 0)) {
    throw new Error('min_population must be a whole number, 0 or more.');
  }

  let stateFips = null;
  if (typeof state === 'string' && state !== '') {
    stateFips = db.stateFips(state);
    if (stateFips === null) throw new Error(`Unknown state: ${state}`);
  }

  const inState = db.counties.filter(c => stateFips === null || c.state === stateFips);
  // Like the state filter, the population limit chooses which counties are
  // compared. Scales and percentiles stay national.
  const usePopulation = minPopulation !== undefined;
  const countyIds = inState
    .filter(c => !usePopulation || (c.population !== null && c.population >= minPopulation))
    .map(c => c.fips);

  const signals = measures.map(m => ({
    key: m.key,
    dataset: db.dataset(m.key),
    weight: m.weight ?? 1,
    threshold: isFiniteNumber(m.max)
      ? { operator: 'max', value: m.max }
      : isFiniteNumber(m.min) ? { operator: 'min', value: m.min } : undefined,
  }));

  const { records } = composite.combine(countyIds, signals);
  const ranked = composite.rank(records, countyIds);
  const unranked = composite.unranked(records, countyIds);

  // composite.rank breaks equal scores by FIPS, so a shared score needs saying.
  const shared = new Map();
  for (const row of ranked) shared.set(row.score, (shared.get(row.score) || 0) + 1);

  const byFips = countyMap(db);
  const results = ranked.slice(0, count ?? 10).map((row, i) => {
    const county = byFips.get(row.fips);
    const values = {};
    for (const key of keys) {
      values[key] = {
        value: db.value(key, row.fips).value,
        percentile: db.percentile(key, row.fips),
      };
    }
    return {
      rank: i + 1,
      fips: row.fips,
      name: county.name,
      state: county.stateName,
      population: county.population,
      concernScore: Math.round(row.score * 10) / 10,
      sharedBy: shared.get(row.score),
      rankRange: [row.low, row.high],
      values,
    };
  });

  const leftOut = {
    missing: unranked.missing,
    excluded: unranked.excluded,
    byMeasure: unranked.inputs.map(x => ({ key: x.key, title: x.title, total: x.total })),
  };
  if (usePopulation) {
    leftOut.population = {
      min: minPopulation,
      below: inState.filter(c => c.population !== null && c.population < minPopulation).length,
      unknown: inState.filter(c => c.population === null).length,
    };
  }
  const small = results.some(r => r.population !== null && r.population < SMALL_COUNTY);
  const topCount = ranked.length ? shared.get(ranked[0].score) : 0;
  const topTie = topCount > 1 ? { count: topCount, concernScore: Math.round(ranked[0].score * 10) / 10 } : null;

  return {
    results,
    compared: ranked.length,
    total: countyIds.length,
    leftOut,
    topTie,
    cautions: cautionsFor(db, keys, { small, population: usePopulation, topTie: topCount }),
  };
}
