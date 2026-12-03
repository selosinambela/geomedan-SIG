/* Public research view; only pipeline outputs are shown. */
'use strict';
(() => {
const D=window.GEOMEDAN_DATA, C=window.LC, $=id=>document.getElementById(id);
if(!D||!C){$('main').innerHTML='<p class="container">Data penelitian belum tersedia. Jalankan pipeline atau buka laporan.</p>';return;}
const S=D.summary,F=D.facilities.features,E=S.evaluation,esc=C.escapeHTML;
const num=(v,d=0)=>Number.isFinite(v)?v.toLocaleString('id-ID',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';
const pct=v=>v===null?'—':num(v*100,2)+'%';
const date=v=>new Date(v).toLocaleDateString('id-ID',{day:'numeric',month:'long',year:'numeric'});
const color=c=>C.colors[C.classes.indexOf(c)]||'#64756d';
const set=(id,html)=>$(id).innerHTML=html;
const link=(url,label)=>'<a href="'+esc(C.safeURL(url))+'" target="_blank" rel="noopener">'+esc(label)+'</a>';
const table=(headers,rows)=>'<table><thead><tr>'+headers.map(h=>'<th scope="col">'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
const stat=(value,label,note='')=>'<div class="stat"><strong>'+value+'</strong><span>'+esc(label)+'</span>'+(note?'<small>'+esc(note)+'</small>':'')+'</div>';
const swatch=c=>'<i class="swatch" style="background:'+color(c)+'"></i>';
const tag=status=>'<span class="tag '+(status==='Tersedia'||status==='Selesai'?'ready':'pending')+'">'+esc(status)+'</span>';
const details=rows=>rows.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+v+'</dd>').join('');
let map,layer,errorMap,baseLayer,selected=null,visible=F,listLimit=30;
const byId=new Map(F.map(f=>[f.id,f]));
const layerById=new Map();

set('home-stats',stat(num(S.counts.total),'Objek OSM aktual')+stat(num(S.counts.polygons),'Poligon & multipolygon')+stat(num(S.counts.points),'Titik asli')+stat(E.sampling.point_count+' + '+E.sampling.polygon_count,'Sampel titik + poligon'));
$('overview-date').textContent=date(S.source.acquired_at);
$('home-status').textContent=E.references.accepted+' referensi diterima untuk metrik. Kelengkapan atribut dan geometri sudah diperiksa; RMSE, CE90, OA dan Kappa belum dapat disimpulkan tanpa bukti referensi yang memadai.';
set('category-bars',C.classes.map(c=>'<div class="category-row"><div class="bar-label"><span>'+esc(c)+'</span><strong>'+num(S.counts.categories[c])+'</strong></div><div class="bar-track"><div class="bar-fill" style="width:'+100*S.counts.categories[c]/S.counts.total+'%;background:'+color(c)+'"></div></div></div>').join(''));
$('scope-text').textContent=S.counts.total+' objek diterima setelah clipping batas administratif Kota Medan. Batas OSM telah dibandingkan dengan layanan BIG; perbandingan ini tidak menetapkan batas hukum.';
set('source-details',details([['Sumber',link('https://www.openstreetmap.org/copyright','OpenStreetMap · ODbL')],['Akuisisi',esc(date(S.source.acquired_at))],['Batas',link(S.boundary.source_url,'Relasi Kota Medan · kode 12.71')],['Luas batas',num(S.boundary.area_km2,2)+' km² (UTM)'],['CRS', 'GeoJSON EPSG:4326; analisis EPSG:32647'],['Pengolahan',num(S.counts.raw)+' objek query; '+num(S.counts.excluded)+' dikeluarkan; '+num(S.counts.clipped)+' dipotong']]));
const descriptions={'Pendidikan':'Sekolah, TK, college, dan universitas.','Kesehatan':'Rumah sakit, klinik, praktik dokter/dokter gigi, dan farmasi.','Transportasi':'Terminal, stasiun, halte, platform, terminal ferry dan fasilitas aerodrome.','Ruang Terbuka':'Taman, garden, tempat bermain, recreation_ground, dan plaza.'};
set('category-definitions',C.classes.map(c=>'<div><h3>'+swatch(c)+' '+esc(c)+'</h3><p>'+esc(descriptions[c])+'</p></div>').join(''));
set('protocol-table',table(['Dimensi','Kriteria operasional','Metode'],S.quality_protocol.map(r=>[esc(r.dimension),esc(r.criterion),esc(r.method)])));
set('sampling-table',table(['Kategori','Titik','Poligon'],C.classes.map(c=>[esc(c),E.sampling.point_strata[c],E.sampling.polygon_strata[c]]).concat([['<strong>Total</strong>',E.sampling.point_count,E.sampling.polygon_count]])));
set('threshold-table',table(['Metrik','Ambang contoh'],[['OA','≥ '+S.thresholds.oa_pct+'%'],['Kappa','≥ '+S.thresholds.kappa],['CE90','≤ '+S.thresholds.ce90_m+' m (1:5.000)'],['Completeness','≥ '+S.thresholds.completeness_pct+'%'],['Geometri invalid','0'],['Overlap / sliver','Kandidat >1 m² / <1 m²; perlu tinjauan']]));
const refs=D.official_evidence?.sources||S.reference_registry;
const bulk=S.bulk_references, labels=E.classification_labels||C.classes;
const I=S.investigation, B=I.boundary;
set('reference-progress',bulk?'<p>'+num(bulk.screening.object_records)+' baris nama dari '+bulk.screening.resources+' berkas sekolah dan rumah sakit disaring bersama layer pendidikan dan RTH Pemko. '+E.classification.n+' label dokumen dan '+E.position.n+' referensi posisi diterima.</p><p><a href="outputs/bulk_acquisition_manifest.csv">Manifest akuisisi</a> · <a href="outputs/references_accepted.csv">Keputusan per sampel</a></p>':'');
set('reference-table',table(['Instansi / sumber','Batas penggunaan','Status'],refs.map(r=>[link(r.url,r.agency),esc(r.evidence||r.note||''),tag('Kandidat')])));
set('evaluation-banner','<div><h2>'+E.classification.n+'/'+E.sampling.polygon_count+' label poligon · '+E.position.n+'/'+E.sampling.point_count+' titik homolog</h2><p>Akurasi posisi absolut belum terukur. Belum ada koordinat pembanding untuk titik fisik yang sama dengan ketelitian terdokumentasi.</p></div>');
set('qa-stats','<dl class="details">'+details([['Nama terisi',num(S.completeness.name_ratio_pct,2)+'% · ambang '+S.thresholds.completeness_pct+'%'],['Geometri invalid',num(S.topology.invalid_clean)],['Kandidat overlap',num(S.topology.overlap_candidates)],['Kandidat duplikasi',num(I.duplicate_candidates)]])+'</dl>');
set('design-results',C.classes.map(category=>{
 const {accepted,selected}=E.coverage_by_category?.[category]?.classification||{accepted:0,selected:E.sampling.polygon_strata[category]};
 return '<div class="category-row"><div class="bar-label"><span>'+esc(category)+'</span><strong>'+accepted+' / '+selected+'</strong></div><div class="bar-track" aria-hidden="true"><div class="bar-fill" style="width:'+(selected?100*accepted/selected:0)+'%;background:'+color(category)+'"></div></div></div>';
}).join(''));
$('classification-status').textContent='Batang menunjukkan bagian sampel yang telah diverifikasi per kategori. Sampel yang berhasil dicocokkan belum mewakili semua objek.';
const school=S.school_audit;
if(school){
 $('school-audit-details').hidden=false;
 const a=school.agreement_m;
 set('school-audit-result','<p><strong>Kecocokan identitas:</strong> '+num(school.matched.Poligon)+' poligon dan '+num(school.matched.Titik)+' titik cocok dengan daftar sekolah Kemendikdasmen. Hasil ini tidak menguji ketepatan batas poligon.</p>'+
 (a.n?'<p><strong>Selisih koordinat:</strong> '+a.n+' pasangan OSM–Pemko. Median '+num(a.median_m,1)+' m; persentil 90 '+num(a.p90_empirical,1)+' m. Selisih yang jauh lebih besar pada sebagian pasangan tidak menunjukkan sumber mana yang keliru.</p>'+
 '<div class="two-column school-visuals"><figure><img class="chart school-chart" src="outputs/charts/selisih_sekolah.png" alt="Grafik jarak setiap pasangan titik sekolah, diurutkan dari kecil ke besar"><figcaption>Setiap titik menunjukkan satu pasangan. Sumbu jarak berskala logaritmik.</figcaption></figure><figure><img class="chart school-map" src="assets/school-pair-map.svg" alt="Peta Kota Medan dengan garis yang menghubungkan titik OSM dan koordinat Pemko"><figcaption>Garis menghubungkan lokasi yang tercatat di dua sumber; tidak menunjukkan arah kesalahan.</figcaption></figure></div>':'')+
 '<p class="small-note"><a href="outputs/school_audit.json">Statistik lengkap, termasuk Moran I</a> · <a href="outputs/school_identity_census.json">Daftar kecocokan</a>'+(a.n?' · <a href="outputs/school_agreement_pairs.csv">Pasangan koordinat</a>':'')+'</p>');
}
// Additional audit is generated from archived official records; original study remains separate.
const A=window.GEOMEDAN_AUDIT_LANJUTAN;
const finalRun=window.GEOMEDAN_FINAL;
const finalStudy=finalRun?.parent_run_id===S.run_id ? finalRun : null;
if(A && A.parent_run_id===S.run_id){
 const q=A.classification,p=A.position_relative,k=A.point_area;
 const correct=q.matrix.reduce((n,row,i)=>n+row[i],0);
 $('evaluation-banner').querySelector('h2').textContent='Desain awal: '+E.classification.n+'/'+E.sampling.polygon_count+' label poligon · '+E.position.n+'/'+E.sampling.point_count+' titik homolog';
 $('home-status').textContent+=' Audit tambahan: '+q.n+' poligon sekolah dan '+p.n+' pasangan koordinat produk pemerintah telah dianalisis.';
 $('school-audit-result').insertAdjacentHTML('beforeend',
 '<article class="section-divider"><h2>Uji klasifikasi lembaga pendidikan</h2><p>Seluruh '+q.n+' poligon sekolah/TK yang terhubung satu-ke-satu dengan registri diperiksa per strata tag OSM. Label rujukan berasal dari bentuk pendidikan pada registri resmi; bukan dari tag OSM.</p>'+
 '<div class="metric-inline"><div><strong>'+correct+'/'+q.n+'</strong><span>Label sesuai</span></div><div><strong>'+pct(q.oa)+'</strong><span>OA audit sekolah</span></div><div><strong>'+num(q.kappa,4)+'</strong><span>Kappa</span></div></div>'+
 '<div class="table-scroll">'+table(['Ref / OSM','Sekolah','PAUD','Lainnya'],q.matrix.map((r,i)=>[esc(q.labels[i]),...r.map(v=>num(v))]))+'</div><div class="table-scroll">'+table(['Kelas','PA','UA'],q.labels.map((v,i)=>[esc(v),pct(q.pa[i]),pct(q.ua[i])]))+'</div>'+
 '<p class="small-note">'+(q.n-correct)+' label berbeda. PA PAUD '+pct(q.pa[1])+'. Temuan berlaku pada sekolah yang berhasil dihubungkan ke registri; bukan akurasi seluruh fasilitas atau ketepatan batas area. <a href="outputs/audit_lanjutan/klasifikasi_104.csv">Bukti per objek</a>.</p></article>'+
 '<article class="section-divider"><h2>Uji konsistensi posisi produk pemerintah</h2><p>'+p.n+' pasangan titik BKAD dan tabel Pemko dipilih secara berstrata dari '+p.frame_n+' pasangan identitas unik, tanpa penyaringan berdasarkan jarak. Ini studi tambahan, bukan referensi titik homolog OSM.</p>'+
 '<div class="metric-inline"><div><strong>'+num(p.rmse_2d,1)+' m</strong><span>RMSE selisih 2D</span></div><div><strong>'+num(p.median_m,1)+' m</strong><span>Median selisih</span></div><div><strong>'+num(p.p90_empirical,1)+' m</strong><span>P90 empiris</span></div></div>'+
 '<div class="two-column school-visuals"><figure><img class="chart" src="outputs/audit_lanjutan/grafik_selisih.png" alt="Grafik 50 selisih koordinat produk pemerintah"><figcaption>Jarak setiap pasangan; urutan kecil ke besar.</figcaption></figure><figure><img class="chart" src="outputs/audit_lanjutan/peta_selisih.png" alt="Peta 50 pasangan titik pemerintah"><figcaption>Garis menghubungkan lokasi tercatat dari dua produk.</figcaption></figure></div>'+
 '<div class="table-scroll">'+table(['Ukuran','Hasil'],[['RMSE selisih X / Y',num(p.rmse_x,1)+' / '+num(p.rmse_y,1)+' m'],['Pergeseran rata-rata X / Y',num(p.mean_dx,1)+' / '+num(p.mean_dy,1)+' m'],['Moran I (eksploratif)',num(p.moran.i,4)+' (p='+num(p.moran.p_value,3)+')'],['CE90 akurasi absolut','Belum tersedia']])+'</div>'+
 '<p class="small-note">Ketelitian, sumber pengukuran independen, dan titik fisik homolog belum terbukti. P90 selisih tidak sama dengan CE90 akurasi. <a href="outputs/audit_lanjutan/posisi_rel_50.csv">50 pasangan</a> · <a href="outputs/audit_lanjutan/posisi_rel_semua.csv">Seluruh 61 pasangan</a>.</p></article>'+
 '<article class="section-divider"><h2>Lokasi instansi terhadap area OSM</h2><p>'+k.n+' poligon sekolah dapat dibandingkan dengan koordinat instansi: '+k.inside+' koordinat di dalam atau tepat pada batas, '+k.outside+' di luar. Ini pemeriksaan hubungan titik-area, bukan uji posisi homolog. <a href="outputs/audit_lanjutan/titik_terhadap_area.csv">Daftar perbandingan</a>.</p><p><a href="outputs/audit_lanjutan/lampiran_evaluasi.pdf">Lampiran evaluasi tambahan (PDF)</a> · <a href="qgis/audit-lanjutan.gpkg" download>GeoPackage enam layer audit</a></p></article>');
}
set('accuracy-metrics','<div><strong>'+pct(E.classification.oa)+'</strong><span>OA subset</span></div><div><strong>'+num(E.classification.kappa,4)+'</strong><span>Kappa subset</span></div><div><strong>'+E.classification.n+'</strong><span>Label ditelaah</span></div>');
set('confusion-matrix',table(['Ref / OSM',...labels],E.classification.matrix.map((row,i)=>[esc(labels[i]),...row.map(v=>E.classification.n?num(v):'—')])));
set('class-accuracy',table(['Kategori','PA subset','UA subset'],labels.map((c,i)=>[esc(c),pct(E.classification.pa[i]),pct(E.classification.ua[i])])));
set('position-metrics',E.position.n?table(['Metrik','Hasil'],[['RMSE X / Y',num(E.position.rmse_x,3)+' / '+num(E.position.rmse_y,3)+' m'],['RMSE 2D',num(E.position.rmse_2d,3)+' m'],['CE90 estimasi',num(E.position.ce90_estimate,3)+' m'],['P90 empiris',num(E.position.p90_empirical,3)+' m']]):'<p>RMSE dan CE90 akurasi, bias absolut, serta pola residual posisi belum dapat dihitung. Angka perbandingan sekolah menggunakan koordinat antarsumber tanpa bukti titik yang sepadan.</p>');
set('bias-results',E.position.n?table(['Ukuran','Hasil'],[['Rata-rata dx / dy',num(E.position.mean_dx,3)+' / '+num(E.position.mean_dy,3)+' m'],['Besar bias',num(E.position.bias_m,3)+' m'],["Moran’s I",num(E.spatial_autocorrelation.i,4)],['p-value permutasi',num(E.spatial_autocorrelation.p_value,4)]])+'<p class="small-note">'+esc(E.spatial_autocorrelation.reason||E.spatial_autocorrelation.weights)+'</p>':'');
const DC=E.design_classification, DP=E.design_position;
const intervals=[['Rata-rata dx',E.position.mean_dx_ci95],['Rata-rata dy',E.position.mean_dy_ci95],['RMSE 2D populasi',DP.ci95?.rmse_2d]].filter(([,v])=>v).map(([k,v])=>[k,v.map(x=>num(x,3)).join(' s.d. ')+' m']);
if(DC.ci95?.oa)intervals.push(['OA populasi',DC.ci95.oa.map(pct).join(' s.d. ')]);
set('uncertainty-results',intervals.length?table(['Ukuran','Interval 95%'],intervals):'<p class="small-note">Estimasi dan interval populasi ditahan karena cakupan referensi belum lengkap.</p>');
$('error-map').hidden=!E.position.n;
$('error-map-caption').hidden=!E.position.n;
$('error-map-caption').textContent='Titik berwarna menurut residual posisi terhadap toleransi.';
set('attribute-results',table(['Atribut','Terisi','Persentase','Penilaian'],S.completeness.attributes.map(a=>[esc(a.label),a.filled+'/'+a.total,num(a.ratio_pct,2)+'%',esc(a.status)])));
set('investigation-results','<p class="small-note">Overlap: '+(I.overlap_geometry_relations.containment||0)+' kontainmen dan '+(I.overlap_geometry_relations.partial_overlap||0)+' irisan sebagian. '+(bulk?.pair_review?.pairs_with_reference_candidates||0)+' pasangan overlap atau duplikasi memiliki tautan kandidat referensi.</p>');
if(finalStudy){
 const q=finalStudy.quality,p=finalStudy.position_relative,c=finalStudy.classification.srs100;
 const checks=q.duplicate_review;
 $('investigation-results').insertAdjacentHTML('beforeend',
  '<p class="small-note">'+num(checks.identitas_sama)+' pasangan cocok ke NPSN yang sama; pengelompokan mengubah '+num(q.analysis_keys_before)+' menjadi '+num(q.analysis_keys_after)+' kunci analisis tanpa menghapus geometri. '+num(checks.tertahan)+' kandidat duplikasi tertahan. <a href="outputs/finalisasi/keputusan_pasangan.csv">Keputusan per pasangan</a>.</p>');
 $('school-audit-result').insertAdjacentHTML('beforeend',
  '<article class="section-divider"><h2>Sampel berstrata dan pemeriksaan citra</h2>'+
  '<p>Sampel acak '+num(c.n)+' dari 104 poligon terhubung: OA '+pct(c.oa)+' dan Kappa '+num(c.kappa,4)+'. Hasil utama tetap sensus 104: '+finalStudy.classification.mismatches_outside_sample+' ketidaksesuaian berada di luar sampel. <a href="outputs/finalisasi/klasifikasi_sampel_100.csv">Sampel dan peluang inklusi</a>.</p>'+
  '<p>Dua produk BIG memberi raster berisi data di tiga lokasi tanpa ketelitian independen yang terdokumentasi di petak uji. Esri/Vantor: piksel '+num(finalStudy.imagery.esri[0].gsd_m,2)+' m, metadata akurasi '+num(finalStudy.imagery.esri[0].metadata_accuracy_m,2)+' m. Tidak ada titik yang dapat diterima sebagai kontrol homolog dengan target CE90 2,5 m. <a href="data/references/imagery_screening.json">Bukti pemeriksaan citra</a>.</p>'+
  '<figure><img class="chart" src="outputs/audit_lanjutan/grafik_residual.png" alt="Sebaran selisih easting dan northing untuk 50 pasangan koordinat"><figcaption>Residual antarsumber; median ΔX/ΔY '+num(p.median_dx,2)+' / '+num(p.median_dy,2)+' m.</figcaption></figure></article>');
}
set('topology-results','<p class="small-note">Kelengkapan gabungan '+num(S.completeness.ratio_pct,2)+'%; nama tetap di bawah ambang. Ada '+S.topology.sliver_candidates+' kandidat sliver dan '+S.topology.duplicate_geometry_groups+' kelompok geometri identik. Gap tidak berlaku pada fasilitas diskret.</p>');
set('boundary-results',B.big_area_km2?'<p>Irisan / gabungan batas OSM–BIG '+num(100*B.intersection_over_union,2)+'%; selisih '+num(B.symmetric_difference_km2,3)+' km². '+B.crossing_reference_ids.length+' objek memotong batas BIG. '+link(B.source_url,'Sumber BIG')+'.</p>':'');
set('audit-table',table(['Dimensi','Bobot','Status','Bukti'],S.audit.map(d=>[esc(d.dimension),d.weight+'%',esc(d.status),esc(d.evidence)])));
set('conclusion-lead','<p><strong>'+num(S.counts.total)+' objek OSM</strong> telah disiapkan untuk studi fasilitas publik Kota Medan. Pemeriksaan menemukan '+S.completeness.name_missing+' objek tanpa nama dan '+S.topology.overlap_candidates+' pasangan overlap yang perlu ditinjau. <strong>Akurasi posisi dan klasifikasi belum dapat dinyatakan memenuhi toleransi.</strong></p>');
if(A && A.parent_run_id===S.run_id){$('conclusion-lead').insertAdjacentHTML('beforeend','<p>Audit tambahan atas '+A.classification.n+' poligon sekolah memperoleh OA '+pct(A.classification.oa)+' dan Kappa '+num(A.classification.kappa,4)+'. '+A.position_relative.n+' pasangan koordinat resmi menunjukkan median selisih '+num(A.position_relative.median_m,1)+' m. Hasil relatif ini tidak membuktikan akurasi absolut atau seluruh populasi.</p>');}
set('limitations',S.limitations.map(t=>'<li>'+esc(t)+'</li>').join(''));
set('recommendations',S.recommendations.map(t=>'<li>'+esc(t)+'</li>').join(''));
set('checklist-table',table(['Butir tugas','Status','Bukti'],(finalStudy?.checklist||S.checklist).map(c=>[esc(c.item),tag(c.status),esc(c.evidence)])));
const downloads=[['docs/FINALISASI.txt','Laporan evaluasi','Metode, temuan, checklist dan keterbatasan','MD'],['outputs/laporan_final.pdf','Laporan siap baca','Laporan utama dan lampiran finalisasi','PDF'],['data/clean/facilities.geojson','Dataset fasilitas','Seluruh objek bersih, atribut dan riwayat','GeoJSON'],['outputs/facilities.csv','Tabel atribut','Identitas, kategori, waktu dan tag sumber','CSV'],['qgis/GeoMedan-Final.qgz','Proyek QGIS','Buka dari ZIP lengkap agar layer relatif tersedia','QGZ'],['qgis/geomedan.gpkg','GeoPackage','Layer analisis EPSG:32647','GPKG'],['outputs/peta-fasilitas.pdf','Peta sebaran fasilitas','Layout QGIS dengan sumber, legenda dan skala','PDF'],['outputs/samples.csv','Daftar sampel','50 titik dan 100 poligon; seed dan peluang inklusi','CSV'],['outputs/finalisasi/metadata.json','Metadata kualitas','Sumber, toleransi dan hasil final; metadata awal tetap tersedia','JSON'],['outputs/summary.json','Hasil evaluasi terstruktur','Sumber angka website dan laporan','JSON'],['outputs/finalisasi/checksums.json','Checksum final','Pemeriksaan integritas hasil final','JSON'],['data/raw/facilities_osm.json','Data mentah OSM','Respons Overpass asli sebelum cleaning','JSON']];
set('downloads',downloads.map(([url,title,note,type])=>'<a class="download" href="'+url+'" download><div><strong>'+title+'</strong><p>'+note+'</p></div><span class="file-type">'+type+'</span></a>').join(''));
set('run-details',details([['Run ID',esc(S.run_id)],['Dibangun',esc(date(S.generated_at))],['SHA-256 dataset','<code>'+esc(S.dataset_sha256)+'</code>'],['QGIS',esc(S.qgis.qgis_version)],['Publikasi','Paket GitHub Pages tersedia; status publikasi daring belum diverifikasi.']]));
$('footer-run').textContent='Akuisisi '+date(S.source.acquired_at)+' · '+S.run_id;
set('category-filters',C.classes.map(c=>'<label><input type="checkbox" value="'+esc(c)+'" checked>'+swatch(c)+'<span>'+esc(c)+'</span><span class="filter-count">'+S.counts.categories[c]+'</span></label>').join(''));
set('map-legend',C.classes.map(c=>'<span>'+swatch(c)+esc(c)+'</span>').join(''));

function miniature(){
 const b=D.boundary.features[0].geometry;
 const all=b.type==='Polygon'?b.coordinates.flat():b.coordinates.flat(2);
 const xs=all.map(p=>p[0]),ys=all.map(p=>p[1]),minx=Math.min(...xs),maxx=Math.max(...xs),miny=Math.min(...ys),maxy=Math.max(...ys);
 const scale=Math.min(370/(maxx-minx),350/(maxy-miny)),ox=(450-scale*(maxx-minx))/2;
 const xy=p=>[ox+(p[0]-minx)*scale,370-(p[1]-miny)*scale];
 const paths=g=>(g.type==='Polygon'?[g.coordinates]:g.coordinates).map(poly=>poly.map(r=>'M'+r.map(p=>xy(p).map(x=>x.toFixed(2)).join(',')).join('L')+'Z').join(' ')).join(' ');
 let svg='<svg viewBox="0 0 450 400" role="img" aria-label="Sebaran '+F.length+' objek aktual dalam batas Kota Medan"><path d="'+paths(b)+'" fill="#e0ebe4" stroke="#659780" stroke-width="1.2" fill-rule="evenodd"/>';
 for(const f of F){const g=f.geometry,c=color(f.properties.category);if(g.type==='Point'){const [x,y]=xy(g.coordinates);svg+='<circle cx="'+x+'" cy="'+y+'" r="1.8" fill="'+c+'" opacity=".8"/>';}else if(['Polygon','MultiPolygon'].includes(g.type)){svg+='<path d="'+paths(g)+'" fill="'+c+'" stroke="'+c+'" stroke-width=".4" fill-rule="evenodd" opacity=".75"/>';}}
 svg+='<path d="M410 55V20m-6 9 6-9 6 9" stroke="#004B3D" fill="none"/><text x="410" y="72" text-anchor="middle" font-size="12" fill="#004B3D">U</text><text x="18" y="390" font-size="10" fill="#566D66">© OpenStreetMap contributors · EPSG:4326</text></svg>';
 set('overview-map',svg);
}
miniature();
function popup(f){
 const p=f.properties,t=p.tags||{};
 const address=Object.entries(t).filter(([k])=>k.startsWith('addr:')).map(([k,v])=>k.slice(5)+': '+v).join(' · ');
 return '<span class="tag">'+esc(p.category)+'</span><h3>'+esc(p.name||'Nama belum tersedia')+'</h3><p>'+esc(p.id)+' · '+esc(f.geometry.type)+'</p>'+(address?'<p>'+esc(address)+'</p>':'')+'<p>Akses: '+esc(t.access||'belum tercatat')+'</p><p>'+esc(p.validation_status)+'</p><p>'+link(p.source_url,'Buka objek asli di OpenStreetMap')+'</p><p class="muted">Akuisisi '+esc(date(p.acquired_at))+' · ODbL</p><details><summary>Atribut sumber dan pengolahan</summary><pre>'+esc(JSON.stringify(t,null,2))+'</pre><p>'+p.history.map(esc).join('; ')+'</p></details>';
}
function initMap(){
 if(map)return;
 if(!window.L){set('map','<p class="empty-state">Komponen peta tidak dapat dimuat. Daftar objek tetap tersedia.</p>');return;}
 map=L.map('map',{preferCanvas:true,scrollWheelZoom:true});
 const boundary=L.geoJSON(D.boundary,{style:{color:'#537f6b',weight:1.5,fillColor:'#eef4ed',fillOpacity:.65},interactive:false}).addTo(map);
 L.control.scale({imperial:false}).addTo(map);
 map.fitBounds(boundary.getBounds(),{padding:[15,15]});
 baseLayer=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap contributors'});
 baseLayer.on('tileerror',()=>{if($('basemap-toggle').checked){$('basemap-toggle').checked=false;map.removeLayer(baseLayer);}});
 const qaLayer=L.geoJSON(D.topology_overlaps||{type:'FeatureCollection',features:[]},{style:{color:'#b04d35',weight:2,fillOpacity:.55},onEachFeature:(f,l)=>l.bindPopup('<strong>Kandidat overlap</strong><p>'+esc(f.properties.name_a||f.properties.id_a)+' / '+esc(f.properties.name_b||f.properties.id_b)+'</p><p>'+num(f.properties.area_m2,2)+' m² · '+esc(f.properties.geometry_relation)+'</p><p>Belum diputuskan sebagai kesalahan.</p>')});
 const refBoundary=L.geoJSON(D.boundary_reference||{type:'FeatureCollection',features:[]},{style:{color:'#4A6491',weight:2,dashArray:'6 4',fill:false},onEachFeature:(f,l)=>l.bindPopup('Batas pembanding BIG · Juni 2026. Lihat rincian pada Evaluasi.')});
 $('overlap-toggle').onchange=e=>{if(e.target.checked)qaLayer.addTo(map).bringToFront();else map.removeLayer(qaLayer);};
 $('boundary-toggle').onchange=e=>{if(e.target.checked)refBoundary.addTo(map).bringToFront();else map.removeLayer(refBoundary);};
 renderFeatures();
}
function renderList(){
 set('facility-list',visible.slice(0,listLimit).map(f=>'<button class="facility-item" data-id="'+esc(f.id)+'">'+swatch(f.properties.category)+'<span><strong>'+esc(f.properties.name||'Nama belum tersedia')+'</strong><small>'+esc(f.id)+' · '+esc(f.properties.category)+'</small></span></button>').join('')||'<p class="empty-state">Tidak ada objek sesuai filter. Ubah pencarian atau atur ulang filter.</p>');
 $('more-results').hidden=visible.length<=listLimit;
 $('result-count').textContent=num(visible.length)+' objek';
}
function renderFeatures(){
 visible=C.filterFeatures(F,{search:$('map-search').value,categories:[...document.querySelectorAll('#category-filters input:checked')].map(i=>i.value),geometry:$('geometry-filter').value,sample:$('sample-filter').value});
 renderList();
 if(!map)return;
 if(layer)map.removeLayer(layer);
 layerById.clear();
 layer=L.geoJSON({type:'FeatureCollection',features:visible},{style:f=>({color:color(f.properties.category),weight:1.3,fillOpacity:.4}),pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:4.5,color:'white',weight:.8,fillColor:color(f.properties.category),fillOpacity:.9}),onEachFeature:(f,l)=>{l.bindPopup(popup(f),{maxWidth:320});layerById.set(f.id,l);}}).addTo(map);
}
function initErrorMap(){
 if(errorMap||!window.L)return;
 errorMap=L.map('error-map',{preferCanvas:true,scrollWheelZoom:false});
 const boundary=L.geoJSON(D.boundary,{style:{color:'#537f6b',weight:1,fillColor:'#eef4ed',fillOpacity:.65},interactive:false}).addTo(errorMap);
 errorMap.fitBounds(boundary.getBounds(),{padding:[8,8]});
 const sample=F.filter(f=>f.properties.sample_position);
 L.geoJSON({type:'FeatureCollection',features:sample},{pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:4,color:'#fff',weight:.6,fillColor:Number.isFinite(f.properties.error_m)?f.properties.error_m>S.thresholds.ce90_m?'#b04d35':'#007F73':'#77897f',fillOpacity:.9}),onEachFeature:(f,l)=>l.bindPopup(popup(f))}).addTo(errorMap);
}
function route(){
 const name=location.hash.slice(1),pages=['beranda','peta','metodologi','evaluasi','kesimpulan','dokumentasi'];
 if(name==='main'){$('main').focus();return;}
 const active=pages.includes(name)?name:'beranda';
 for(const id of pages)$(id).hidden=id!==active;
 document.querySelectorAll('#navigation a').forEach(a=>{if(a.hash==='#'+active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
 $('navigation').classList.remove('open');$('menu-toggle').setAttribute('aria-expanded','false');
 if(active==='peta'){initMap();requestAnimationFrame(()=>map?.invalidateSize());}
 if(active==='evaluasi'&&E.position.n&&$('position-details').open){initErrorMap();requestAnimationFrame(()=>errorMap?.invalidateSize());}
 window.scrollTo(0,0);
 document.title=({'beranda':'Beranda','peta':'Jelajah Peta','metodologi':'Data & Metodologi','evaluasi':'Evaluasi','kesimpulan':'Kesimpulan','dokumentasi':'Dokumentasi'}[active])+' · GeoMedan SIG 2.0';
}
$('menu-toggle').onclick=()=>{const open=$('navigation').classList.toggle('open');$('menu-toggle').setAttribute('aria-expanded',String(open));};
document.querySelectorAll('#navigation a').forEach(a=>a.addEventListener('click',()=>{$('navigation').classList.remove('open');$('menu-toggle').setAttribute('aria-expanded','false');}));
for(const id of ['map-search','geometry-filter','sample-filter'])$(id).addEventListener(id==='map-search'?'input':'change',()=>{listLimit=30;renderFeatures();});
$('category-filters').addEventListener('change',()=>{listLimit=30;renderFeatures();});
$('reset-filters').onclick=()=>{$('map-search').value='';$('geometry-filter').value='all';$('sample-filter').value='all';document.querySelectorAll('#category-filters input').forEach(i=>i.checked=true);listLimit=30;renderFeatures();};
$('more-results').onclick=()=>{listLimit+=30;renderList();};
$('facility-list').addEventListener('click',event=>{const button=event.target.closest('[data-id]');if(!button||!map)return;const l=layerById.get(button.dataset.id);if(!l)return;if(l.getBounds)map.fitBounds(l.getBounds(),{padding:[45,45],maxZoom:17});else map.setView(l.getLatLng(),17);l.openPopup();});
$('basemap-toggle').onchange=event=>{if(!map)return;if(event.target.checked)baseLayer.addTo(map);else map.removeLayer(baseLayer);};
$('fit-map').onclick=()=>{if(map)map.fitBounds(L.geoJSON(D.boundary).getBounds(),{padding:[15,15]});};
$('position-details').addEventListener('toggle',()=>{if(E.position.n&&$('position-details').open){initErrorMap();requestAnimationFrame(()=>errorMap?.invalidateSize());}});
window.addEventListener('hashchange',route);
window.addEventListener('popstate',route);
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',event=>{
 if(a.hash==='#main')return;
 if(!document.querySelector('section.page'+a.hash))return;
 event.preventDefault();history.pushState(null,'',a.hash);route();
}));
const header=document.querySelector('.site-header');
function headerSpace(){document.documentElement.style.setProperty('--header-offset',getComputedStyle(header).position==='sticky'?Math.ceil(header.getBoundingClientRect().height)+'px':'0px');}
new ResizeObserver(headerSpace).observe(header);window.addEventListener('resize',headerSpace);headerSpace();
document.addEventListener('keydown',event=>{if(event.key==='Escape'){$('navigation').classList.remove('open');$('menu-toggle').setAttribute('aria-expanded','false');}});
document.addEventListener('click',event=>{if(!header.contains(event.target)){$('navigation').classList.remove('open');$('menu-toggle').setAttribute('aria-expanded','false');}});
renderList();route();
})();
