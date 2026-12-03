import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createHash } from 'node:crypto';
const html=fs.readFileSync('index.html','utf8'),js=fs.readFileSync('assets/app.js','utf8');
new vm.Script(js, { filename: 'assets/app.js' });
const context={window:{}};vm.runInNewContext(fs.readFileSync('assets/research-data.js','utf8'),context);
const data=context.window.GEOMEDAN_DATA;
assert.deepEqual(JSON.parse(JSON.stringify(data.summary)),JSON.parse(fs.readFileSync('outputs/summary.json','utf8')));
assert.deepEqual(JSON.parse(JSON.stringify(data.facilities)),JSON.parse(fs.readFileSync('data/clean/facilities.geojson','utf8')));
const finalFile='outputs/finalisasi/metadata.json';
const final=JSON.parse(fs.readFileSync(finalFile,'utf8'));
vm.runInNewContext(fs.readFileSync('assets/finalisasi.js','utf8'),context);
assert.deepEqual(JSON.parse(JSON.stringify(context.window.GEOMEDAN_FINAL)),final);
assert.equal(final.parent_run_id,data.summary.run_id);
assert.equal(final.checklist.length,10);
assert.equal(final.position_relative.absolute_ce90_m,null);
for(const [file,hash] of Object.entries(JSON.parse(fs.readFileSync('outputs/finalisasi/checksums.json','utf8')))){
 assert.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'),hash,'final evidence changed: '+file);
}
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(new Set(ids).size,ids.length,'duplicate HTML ids');
for(const match of js.matchAll(/\$\('([^']+)'\)/g))assert.ok(ids.includes(match[1]),'missing DOM id '+match[1]);
for(const match of html.matchAll(/(?:href|src)="([^"]+)"/g)){
 const value=match[1];if(/^(https?:|#)/.test(value))continue;
 assert.ok(fs.existsSync(value), 'missing local asset '+value);
}
for(const match of js.matchAll(/\['((?:outputs|data|qgis|docs)\/[^']+)'/g))assert.ok(fs.existsSync(match[1]),'missing download '+match[1]);
for(const page of ['beranda','peta','metodologi','evaluasi','kesimpulan','dokumentasi'])assert.ok(ids.includes(page));
assert.ok(!html.includes('SIMULASI'));
assert.ok(!js.includes('C.demo'));
console.log('PASS: six routes, DOM bindings, local assets/downloads, generated data consistency');
