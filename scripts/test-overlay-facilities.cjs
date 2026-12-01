const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,'../dist/data/overlays',n)));
test('complete EPA air, water and NPL inventories retain and deduplicate facility IDs', () => {
  const data = load('epa.json');
  assert.deepEqual(data.audit, {'Major air-program facility': 37865, 'Major NPDES discharger': 7712, 'Superfund NPL program listing': 1766});
  assert.equal(data.points.length, 27709);
  assert.equal(new Set(data.points.map(p => p.id)).size, 27709);
  assert.equal(data.excluded['outside lower 48'], 1107);
  assert.ok(data.points.some(p => new Set(p.groups.map(g => g.type)).size > 1));
  assert.ok(data.points.some(p => p.groups.some(g => g.status === 'TERMINATED')));
  assert.ok(data.points.some(p => p.groups.some(g => g.status === 'DELETED FROM THE FINAL NPL')));
  assert.ok(data.points.some(p => p.groups.some(g => g.date)));
});

test('CMS hospitals collapse critical-access overlap and preserve unknown emergency services', () => {
  const data = load('hospitals.json');
  assert.equal(data.points.length, 6602);
  assert.equal(data.audit['source layer 0'], 6761);
  assert.equal(data.audit['source layer 1'], 1389);
  assert.equal(data.audit['duplicate provider rows collapsed'], 1367);
  const statuses = Object.groupBy(data.points, p => p.groups[0].status);
  assert.equal(statuses['Emergency services listed'].length, 4352);
  assert.equal(statuses['No emergency services listed'].length, 915);
  assert.equal(statuses['Emergency services unknown'].length, 1335);
  assert.ok(data.points.some(p => p.groups.some(g => g.type === 'Critical Access Hospitals')));
});
