import {readFile, writeFile} from 'node:fs/promises';

// Draw the archived comparison vectors without any location service or basemap.
export async function renderSchoolMap(root){
  const read=async file=>JSON.parse(await readFile(new URL(file,root),'utf8'));
  const [summary,boundary,lines]=await Promise.all([
    read('outputs/summary.json'), read('data/clean/boundary.geojson'), read('data/clean/school_agreement_lines.geojson')
  ]);
  if(lines.features.length!==summary.school_audit.agreement_m.n)throw new Error('School pair count differs from research summary');
  const polygons=boundary.features.flatMap(({geometry:g})=>g.type==='Polygon'?[g.coordinates]:g.coordinates);
  const segments=lines.features.map(f=>f.geometry.coordinates);
  const coordinates=[...polygons.flat(2),...segments.flat()];
  const xs=coordinates.map(c=>c[0]),ys=coordinates.map(c=>c[1]);
  const west=Math.min(...xs),east=Math.max(...xs),south=Math.min(...ys),north=Math.max(...ys);
  const lonFactor=Math.cos((south+north)*Math.PI/360);
  const scale=Math.min(560/((east-west)*lonFactor),260/(north-south));
  const point=([lon,lat])=>[320+(lon-(east+west)/2)*lonFactor*scale,158+((north+south)/2-lat)*scale];
  const pair=c=>point(c).map(v=>v.toFixed(2)).join(',');
  const paths=polygons.map(poly=>'<path d="'+poly.map(ring=>'M'+ring.map(pair).join('L')+'Z').join(' ')+'"/>').join('');
  const strokes=segments.map(([a,b])=>'<path d="M'+pair(a)+'L'+pair(b)+'"/>').join('');
  const dots=segments.map(([a,b])=>{
    const [x,y]=point(a),[rx,ry]=point(b);
    return `<circle cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="3.1" fill="#004B3D"/><rect x="${(rx-2.7).toFixed(2)}" y="${(ry-2.7).toFixed(2)}" width="5.4" height="5.4" fill="#4A6491"/>`;
  }).join('');
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 355" role="img" aria-labelledby="title desc">
  <title id="title">Selisih lokasi sekolah di Kota Medan</title>
  <desc id="desc">${segments.length} pasangan titik. Lingkaran: OSM. Kotak: Pemko. Garis menunjukkan selisih koordinat, bukan residual akurasi.</desc>
  <rect width="640" height="355" fill="#F7FAF8"/>
  <g fill="#e4eee9" stroke="#537f6b" stroke-width="1.2" fill-rule="evenodd">${paths}</g>
  <g fill="none" stroke="#AC642B" stroke-width="1.4" opacity=".8">${strokes}</g>
  <g stroke="white" stroke-width=".65">${dots}</g>
  <g font-family="Segoe UI, sans-serif" font-size="16" fill="#163F37">
    <text x="584" y="33">↑ U</text>
    <circle cx="55" cy="317" r="4" fill="#004B3D"/><text x="67" y="322">Titik OSM</text>
    <rect x="195" y="313" width="8" height="8" fill="#4A6491"/><text x="210" y="322">Koordinat Pemko</text>
    <path d="M384,317h16" stroke="#AC642B" stroke-width="2"/><text x="410" y="322">Selisih lokasi</text>
    <text x="50" y="345" font-size="12">Batas: © OpenStreetMap contributors · Data koordinat pembanding: Pemko Medan</text>
  </g>
</svg>\n`;
  await writeFile(new URL('assets/school-pair-map.svg',root),svg);
}
