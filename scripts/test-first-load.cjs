'use strict';
// Keeps the first-load page weight a checked number.
//
// The first map needs the boundaries, manifest and initial measure.
// My priorities has a separate check for its on-demand inputs below.
//
// Sizes are gzipped, because that is what a visitor actually transfers.
// Run scripts/build-shards.py and scripts/build-geometry.py first; both
// outputs are generated.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const zlib = require('node:zlib');

const root = path.resolve(__dirname, '..');
const dataDir = path.join(root, 'dist', 'data');
const atlasDir = path.join(dataDir, 'atlas-ct-2023');
const layerDir = path.join(atlasDir, 'layers');
const manifestPath = path.join(layerDir, 'manifest.json');
const geometryPath = path.join(atlasDir, 'counties.qd.json');

const ready = fs.existsSync(manifestPath) && fs.existsSync(geometryPath);
const skip = ready ? false : 'run scripts/build-shards.py and scripts/build-geometry.py first';

const KB = 1024;
// The first measure the app shows. initializeDefaultRecipe does not name it,
// so unlike the recipe keys it cannot be read out of the source.
const FIRST_MEASURE = 'cancer:001';

// Measure the bytes on disk, not a re-serialised copy of them. The file is
// what gets served.
const gz = (file) => zlib.gzipSync(fs.readFileSync(file)).length;
const readJson = (file) => JSON.parse(fs.readFileSync(file, 'utf8'));

function defaultRecipeKeys() {
  // Read the keys out of the app rather than repeating them here, so renaming
  // a dataset in one place fails this test instead of passing quietly. The
  // match is anchored inside initializeDefaultRecipe; a loose pattern would
  // catch any ["a:b", 1] pair elsewhere in the file.
  const source = fs.readFileSync(path.join(root, 'dist', 'app.js'), 'utf8');
  const start = source.indexOf('function initializeDefaultRecipe');
  assert.ok(start >= 0, 'initializeDefaultRecipe is gone; this test needs updating');
  const body = source.slice(start, source.indexOf('];', start));
  return [...body.matchAll(/\["([a-z-]+:[a-z0-9-]+)",\s*\d+\]/g)].map(match => match[1]);
}

function shardFile(manifest, key) {
  const separator = key.indexOf(':');
  const family = key.slice(0, separator);
  const id = key.slice(separator + 1);
  const entry = manifest.families[family];
  assert.ok(entry, `${key}: family ${family} is not in the manifest`);
  const listing = entry.datasets.find(dataset => dataset.id === id);
  assert.ok(listing, `${key}: dataset ${id} is not in family ${family}`);
  const file = path.join(layerDir, listing.file);
  assert.ok(fs.existsSync(file), `${key}: shard ${listing.file} is not on disk`);
  return file;
}

// Run the app's actual selection logic with the published manifest. Stop
// before init so this test needs neither a browser nor a network connection.
function pendingKeys() {
  const source = fs.readFileSync(path.join(root, 'dist', 'app.js'), 'utf8');
  const context = {
    d3: require('../dist/vendor/d3.min.js'),
    window: { matchMedia: () => ({}) },
    document: { querySelector: () => null, querySelectorAll: () => [] },
    families: readJson(manifestPath).families, URL,
  };
  vm.runInNewContext(source.replace('  init();', `
    app.data = families;
    initializeDefaultRecipe();
    const keys = () => pendingDatasetRefs().map(([family, dataset]) => family + ':' + dataset.id);
    globalThis.initial = keys();
    app.family = 'composite';
    globalThis.priorities = keys();
    for (const [, dataset] of pendingDatasetRefs()) dataset.records = {};
    globalThis.cached = keys();
  `), context);
  return context;
}

function firstLoadKeys() {
  return Array.from(pendingKeys().initial);
}

test('ranking files are fetched on first use and reused after loading', { skip }, () => {
  const { initial, priorities, cached } = pendingKeys();
  assert.deepStrictEqual(Array.from(initial), [FIRST_MEASURE]);
  assert.deepStrictEqual(Array.from(priorities), defaultRecipeKeys());
  assert.equal(cached.length, 0);
});

test('every default input named by the app exists in the manifest', { skip }, () => {
  const manifest = readJson(manifestPath);
  const keys = defaultRecipeKeys();
  assert.strictEqual(keys.length, 4, `expected 4 default recipe keys, read ${keys.length}`);
  for (const key of keys) shardFile(manifest, key);
});

test('the first load stays inside its budget', { skip }, () => {
  const manifest = readJson(manifestPath);
  const shards = firstLoadKeys().reduce((sum, key) => sum + gz(shardFile(manifest, key)), 0);
  const total = gz(geometryPath) + gz(manifestPath) + shards;
  const kb = Math.round(total / KB);

  assert.ok(total <= 600 * KB, `first load is ${kb} KB gzipped, over the 600 KB budget`);
  // A sudden collapse means a file went missing or emptied, not that the app
  // got faster.
  assert.ok(total >= 300 * KB, `first load is only ${kb} KB gzipped; a file is probably missing`);
});

test('no single shard dominates the first load', { skip }, () => {
  const manifest = readJson(manifestPath);
  for (const key of firstLoadKeys()) {
    const file = shardFile(manifest, key);
    const size = gz(file);
    assert.ok(size <= 100 * KB,
      `${key}: ${path.basename(file)} is ${Math.round(size / KB)} KB gzipped, over the 100 KB limit`);
  }
});

test('lazy loading still beats shipping every layer', { skip }, () => {
  // The claim the migration was made on. Geometry is excluded from both sides
  // because it loads either way; including it would compare the two designs on
  // a cost they share.
  const manifest = readJson(manifestPath);
  const lazy = gz(manifestPath) +
    firstLoadKeys().reduce((sum, key) => sum + gz(shardFile(manifest, key)), 0);
  const eager = ['cancer', 'disasters', 'community', 'hazards', 'healthcare', 'climate']
    .reduce((sum, family) => sum + gz(path.join(dataDir, `${family}.json`)), 0);

  assert.ok(eager >= lazy * 3,
    `shipping every layer is ${Math.round(eager / KB)} KB against ${Math.round(lazy / KB)} KB ` +
    `lazily, only ${(eager / lazy).toFixed(1)}x; the migration no longer pays for its complexity`);
});
