/* Register one independently prepared annual TRI catalog without redating older sources. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
function register(catalog,shard){
  if(catalog.schemaVersion!==1||!Array.isArray(catalog.overlays))throw Error('Invalid overlay catalog');
  if(shard.schemaVersion!==1||!Array.isArray(shard.points)||!shard.points.length||!/^\d{4}-\d{2}-\d{2}$/.test(shard.retrieved||''))throw Error('Invalid TRI snapshot');
  if(!Array.isArray(shard.sourceFiles)||!shard.sourceFiles.length||!shard.sourceFiles.every(x=>/^[a-f0-9]{64}$/.test(x.sha256)))throw Error('TRI source provenance required');
  if(shard.points.some(p=>p.date!=='2024'||!p.id||!p.groups?.length||p.groups.some(g=>!g.type||!['Form R report (2024)','Form A certification (2024)'].includes(g.status))))throw Error('Expected audited 2024 reporting-site schema');
  if(new Set(shard.points.map(p=>p.id)).size!==shard.points.length)throw Error('Duplicate TRI facility identities');
  const releaseCount = shard.points.filter(p => p.releases?.length).length;
  if (!releaseCount || shard.audit?.['mapped facilities with reported on-site releases'] !== releaseCount) throw Error('Expected audited on-site release records');
  const spec={id:'tri',label:'EPA TRI facilities (2024)',file:'tri.json',color:'#ded49a',
    source:'EPA Toxics Release Inventory',sourceUrl:'https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-data-files-calendar-years-1987-present',
    period:'2024 reporting year',relatedFamilies:['air','water','cancer','hazards'],
    caveat:'The release filter shows facilities reporting a positive on-site amount to air, water or land. Other reporting facilities remain available. EPA covers specified chemicals, industries and thresholds. Amounts do not measure exposure, health risk or violations.',
    count:shard.points.length,releaseCount,retrieved:shard.retrieved};
  const overlays = catalog.overlays.filter(entry => entry.id !== 'tri');
  const previous = catalog.overlays.findIndex(entry => entry.id === 'tri');
  const epa = overlays.findIndex(entry => entry.id === 'epa');
  overlays.splice(previous >= 0 ? previous : epa >= 0 ? epa + 1 : overlays.length, 0, spec);
  return {...catalog,overlays};
}
if(require.main===module){
  const args=process.argv.slice(2);
  if(args.length!==2)throw Error('Usage: node scripts/register-tri.cjs <catalog.json> <tri.json>');
  const [catalogPath,shardPath]=args.map(x=>path.resolve(x));
  if(path.dirname(catalogPath)!==path.dirname(shardPath)||path.basename(shardPath)!=='tri.json')throw Error('Catalog and tri.json must share the overlay directory');
  const result=register(JSON.parse(fs.readFileSync(catalogPath,'utf8')),JSON.parse(fs.readFileSync(shardPath,'utf8')));
  const temporary=catalogPath+'.tri-tmp';
  try{fs.writeFileSync(temporary,JSON.stringify(result,null,2)+'\n');fs.renameSync(temporary,catalogPath);}
  finally{if(fs.existsSync(temporary))fs.unlinkSync(temporary);}
  console.log('Registered TRI:',result.overlays.find(entry=>entry.id==='tri').count,'sites; original source metadata preserved.');
}
module.exports={register};
