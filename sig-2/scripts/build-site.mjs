import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderSchoolMap } from './render-school-map.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const target=path.join(root,'dist');
await renderSchoolMap(new URL('../',import.meta.url));
await mkdir(target,{recursive:true});
// Explicit publication allowlist excludes the old project, simulations, browser caches and raw official HTML.
for(const item of ['index.html','assets','data/clean','data/raw','outputs','qgis','docs','README.md','pipeline','scripts','tests','tools','package.json','package-lock.json']){
  await cp(path.join(root,item),path.join(target,item),{recursive:true,filter:src=>!src.endsWith('.qgz~')&&!src.endsWith('-wal')&&!src.endsWith('-shm')&&!src.includes('__pycache__')&&!['download_osm.py','probe_sources.py'].includes(path.basename(src))});
}
await mkdir(path.join(target,'data/references'),{recursive:true});
for(const file of ['registry.json','official_evidence.json','research_attempts.json','sample_reference_search.json','big_medan_boundary.manifest.json','imagery_screening.json'])await cp(path.join(root,'data/references',file),path.join(target,'data/references',file));
// Public docs link to official PDFs; local evidence copies remain in the hand-off package.
const evidence=JSON.parse(await readFile(path.join(root,'data/references/official_evidence.json'),'utf8'));
let refDoc=await readFile(path.join(target,'docs/REFERENSI.md'),'utf8');
for(const [file,id] of [['medan_jkmb_hospitals.pdf','pemko_jkmb'],['kemenhub_km109_2019.pdf','kemenhub_km109_2019']])refDoc=refDoc.replaceAll('../data/references/'+file,evidence.sources.find(s=>s.id===id).url);
await writeFile(path.join(target,'docs/REFERENSI.md'),refDoc);
// Keep the public README honest about which original evidence is only in the local ZIP.
const readme=(await readFile(path.join(target,'README.md'),'utf8'))
  .replace(/^Referensi diterima melalui .*$/m,'[Daftar keputusan referensi](./outputs/references_accepted.csv) tersedia di situs. Berkas observasi asli dan bukti yang diperlukan untuk reproduksi tersimpan dalam paket penyerahan lokal.')
  .replace(/\[Workflow Pages\]\(\.\/\.github\/workflows\/pages\.yml\)/g,'Workflow Pages di paket sumber');
await writeFile(path.join(target,'README.md'),readme);
for(const [file,from,to] of [
  ['PANDUAN.md','[observations.csv](../data/references/observations.csv)','`observations.csv` dalam paket penyerahan lokal'],
  ['DESAIN-SEKOLAH.md','[arsip referensi](../data/references/bulk/)','arsip referensi dalam paket penyerahan lokal'],
]){
  const document=path.join(target,'docs',file);
  await writeFile(document,(await readFile(document,'utf8')).replace(from,to));
}
await rm(path.join(target,'data/references/observations.csv'),{force:true});
await writeFile(path.join(target,'.nojekyll'),'');
const summary=JSON.parse(await readFile(path.join(root,'outputs/summary.json'),'utf8'));
console.log('Built dist: '+summary.counts.total+' real objects; run '+summary.run_id);
