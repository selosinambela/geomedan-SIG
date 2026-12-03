"""Reproducible supplementary thematic and relative-position audit, not absolute accuracy.
Run from project root: python -m scripts.audit_lanjutan (requires geopandas, fiona, shapely,
pyproj, scipy, matplotlib, reportlab, pypdf). Original snapshot and core outputs unchanged.
"""
import csv, json, hashlib, math, statistics, random
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from datetime import datetime, timezone
import fiona
import geopandas as gpd
from shapely.geometry import shape, Point, LineString, mapping
from shapely.ops import transform
from pyproj import Transformer
from pipeline.config import ROOT, REF, OUT, CLEAN
from pipeline.school_audit import RegisterRows, name_key
from pipeline.metrics import classification, position, moran, stratified
from scripts.inspect_bulk_tables import sheets

B=REF/'bulk'; D=OUT/'audit_lanjutan'; D.mkdir(exist_ok=True)
TO=Transformer.from_crs(4326,32647,always_xy=True).transform

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
@lru_cache(None)
def verify(p):
    m=read(p.with_name(p.name+'.manifest.json'))
    assert sha(p)==m['sha256'], f'Checksum mismatch: {p.name}'
    return m

def csvout(name,rows):
    with (D/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def fc(name, rows):
    features=[{'type':'Feature','geometry':mapping(g),'properties':p} for p,g in rows]
    write(D/(name+'.geojson'),{'type':'FeatureCollection','features':features})
    return gpd.GeoDataFrame([p for p,g in rows],geometry=[g for p,g in rows],crs=4326).to_crs(32647)

def main():
    # Verify the original snapshot and original products, never modify their content.
    summary=read(OUT/'summary.json')
    assert sha(ROOT/'data/raw/facilities_osm.json')==summary['dataset_sha256']
    assert sha(CLEAN/'facilities.geojson')==read(OUT/'checksums.json')['data/clean/facilities.geojson']
    fcs=read(CLEAN/'facilities.geojson')['features']; assert len(fcs)==921
    fs={f['id']:f for f in fcs}
    ids={}; by=defaultdict(set)
    pages=sorted(B.glob('register_*.html')); assert len(pages)==63
    for p in pages:
        meta=verify(p); parser=RegisterRows();parser.feed(p.read_text(encoding='utf-8'))
        for _,n,name,form,status,addr,kel in parser.rows:
            r={'npsn':n,'name':name,'form':form,'address':addr,'kelurahan':kel,'file':p.relative_to(REF).as_posix(),'url':meta['source_url'],'sha256':meta['sha256'],'access':meta['acquired_at']}
            if n in ids: assert all(ids[n][k]==r[k] for k in ['name','form','address'])
            ids[n]=r
            if name_key(name):by[name_key(name)].add(n)
    def identify(name,npsn=''):
        m=by.get(name_key(name),set()); npsn=str(npsn or '').strip()
        if npsn in ids and (not m or npsn in m): return npsn,'NPSN'
        if not npsn and len(m)==1:return next(iter(m)),'Nama unik'
        return None,'Tidak unik/cocok'
    # Identity linking uses only names/NPSN, never the comparison tag or distance.
    poly=[]
    for f in fcs:
        if f['geometry']['type'] not in ['Polygon','MultiPolygon']:continue
        t=f['properties']['tags']; tag=t.get('amenity')
        if tag not in ['school','kindergarten']:continue
        n,rule=identify(f['properties']['name'],t.get('ref:npsn',''))
        if n:poly.append((f,n,rule))
    counts=Counter(n for _,n,_ in poly)
    # Class vocabulary frozen by OSM tag definitions and education registry, before sampling.
    official={'SD':'Sekolah dasar/menengah','SMP':'Sekolah dasar/menengah','SMA':'Sekolah dasar/menengah','SMK':'Sekolah dasar/menengah','MI':'Sekolah dasar/menengah','MTs':'Sekolah dasar/menengah','MA':'Sekolah dasar/menengah','TK':'PAUD','KB':'PAUD','SPK KB':'PAUD','SPK TK':'PAUD','SPS':'PAUD','TPA':'PAUD','RA':'PAUD'}
    labels=['Sekolah dasar/menengah','PAUD','Lainnya/tidak sepadan']
    eligible=[]
    for f,n,rule in poly:
        if counts[n]!=1:continue
        r=ids[n]; pred=labels[0] if f['properties']['tags']['amenity']=='school' else labels[1]
        eligible.append({'id':f['id'],'category':pred,'npsn':n,'identity_rule':rule,'osm_name':f['properties']['name'],'osm_tag':f['properties']['tags']['amenity'],'ref_name':r['name'],'ref_form':r['form'],'ref_class':official.get(r['form'],labels[2]),'ref_address':r['address'],'ref_kelurahan':r['kelurahan'],'ref_url':r['url'],'ref_file':r['file'],'ref_sha256':r['sha256'],'ref_access':r['access']})
    # Enumerate every eligible linked polygon across mapped strata; no outcome-based exclusion.
    sample=stratified(eligible,len(eligible),42); assert len(sample)>=100
    crows=[r|{'correct':r['category']==r['ref_class']} for r in sample]
    result=classification([(r['ref_class'],r['category']) for r in crows],labels)
    census=classification([(r['ref_class'],r['category']) for r in eligible],labels)
    csvout('klasifikasi_104.csv',crows)
    clayer=fc('klasifikasi_104',[(r,shape(fs[r['id']]['geometry'])) for r in crows])
    # Official coordinates from the original WFS shapefile. Axis order was checked in source archive.
    src=B/'geoportal_PENDIDIKAN_PT_50K.zip'; m=verify(src)
    coords=defaultdict(lambda:defaultdict(list))
    with fiona.open('zip://'+src.as_posix()) as ds:
        assert ds.crs.to_epsg()==4326
        for f in ds:
            lat,lon=f['geometry']['coordinates']; assert 0<lat<10 and 96<lon<102
            n,rule=identify(f['properties']['NAMOBJ'])
            if n: coords[n]['BKAD'].append({'lon':lon,'lat':lat,'id':str(f['id']),'name':f['properties']['NAMOBJ'],'file':src.relative_to(REF).as_posix(),'url':m['source_url'],'sha256':m['sha256'],'period':'Publikasi 2025; tanggal survei tidak diketahui','publisher':'BKAD / Geoportal Medan'})
    @lru_cache(None)
    def table_rows(p):return {(s['sheet'],r['row']):r['cells'] for s in sheets(p) for r in s['rows']}
    for r in read(B/'reference_index.json'):
        if r['category']!='Pendidikan' or 'lon' not in r:continue
        n,rule=identify(r['name'],r['npsn'])
        if not n:continue
        path=REF/r['source_file']; meta=verify(path)
        cells=table_rows(path)[r['sheet'],r['row']]; assert cells==r['original_cells'],r['ref_id']
        # Check numeric values in the raw cells rather than trusting generated index alone.
        assert r['longitude_raw'] in [str(v).strip() for v in cells.values()] and r['latitude_raw'] in [str(v).strip() for v in cells.values()]
        x,y=float(r['longitude_raw']),float(r['latitude_raw'])
        if 0<x<10 and 96<y<102:x,y=y,x
        assert (x,y)==(r['lon'],r['lat'])
        if not (96<x<102 and 0<y<10):continue
        coords[n]['Pemko'].append({'lon':x,'lat':y,'id':r['ref_id'],'name':r['name'],'file':r['source_file'],'url':meta['source_url'],'sha256':meta['sha256'],'period':str(r['period_raw'] or r['metadata_year'] or 'Tidak tercantum pada baris/metadata'),'publisher':r['publisher'],'dataset':r['dataset_title']})
    def unique(n,source):
        c=coords[n].get(source,[])
        if len({(r['lon'],r['lat']) for r in c})!=1:return None
        return sorted(c,key=lambda r:r['id'])[0]
    # Paired real point records from two official products; not necessarily independent production or homologous.
    pool=[]
    for n in sorted(coords):
        a,b=unique(n,'BKAD'),unique(n,'Pemko')
        if not a or not b:continue
        ax,ay=TO(a['lon'],a['lat']);bx,by=TO(b['lon'],b['lat']);dx,dy=bx-ax,by-ay
        pool.append({'id':n,'category':ids[n]['form'],'school':ids[n]['name'],'registry_url':ids[n]['url'],'registry_sha256':ids[n]['sha256'],**{'bkad_'+k:v for k,v in a.items()},**{'pemko_'+k:v for k,v in b.items()},'dx_m':dx,'dy_m':dy,'distance_m':math.hypot(dx,dy)})
    pairs=stratified(pool,50,42);assert len(pairs)==50
    def stats(rows):
        a=position([(r['dx_m'],r['dy_m']) for r in rows]);a.pop('ce90_estimate');a.pop('mean_dx_ci95');a.pop('mean_dy_ci95');a['median_m']=statistics.median(r['distance_m'] for r in rows);a['maximum_m']=max(r['distance_m'] for r in rows);return a
    pstats=stats(pairs);pmoran=moran([TO(r['bkad_lon'],r['bkad_lat']) for r in pairs],[r['distance_m'] for r in pairs])
    csvout('posisi_rel_50.csv',pairs);csvout('posisi_rel_semua.csv',pool)
    plines=fc('posisi_rel_50',[(r,LineString([(r['bkad_lon'],r['bkad_lat']),(r['pemko_lon'],r['pemko_lat'])])) for r in pairs])
    ppoints=fc('posisi_bkad_50',[(r,Point(r['bkad_lon'],r['bkad_lat'])) for r in pairs])
    ppoints2=fc('posisi_pemko_50',[(r,Point(r['pemko_lon'],r['pemko_lat'])) for r in pairs])
    # Further compare school area membership, never replace a homologous point with a centroid.
    areas=[];af=[];al=[]
    for r in eligible:
        n=r['npsn']; a=unique(n,'BKAD') if coords[n].get('BKAD') else unique(n,'Pemko')
        if a is None:continue
        geom=shape(fs[r['id']]['geometry']);p=Point(a['lon'],a['lat']);projected=transform(TO,geom);pt=transform(TO,p)
        row={'id':r['id'],'npsn':n,'school':r['ref_name'],'source_url':a['url'],'source_file':a['file'],'source_sha256':a['sha256'],'source_id':a['id'],'source_publisher':a['publisher'],'reference_lon':a['lon'],'reference_lat':a['lat'],'inside_or_boundary':bool(projected.covers(pt)),'distance_to_area_m':projected.distance(pt)}
        areas.append(row);af.append((row,p));al.append((row,geom))
    csvout('titik_terhadap_area.csv',areas)
    area_points=fc('titik_terhadap_area',af); area_polys=fc('area_sekolah_pembanding',al)
    gpkg=ROOT/'qgis/audit-lanjutan.gpkg';gpkg.unlink(missing_ok=True)
    layers={'klasifikasi_104':clayer,'posisi_rel_50':plines,'posisi_bkad_50':ppoints,'posisi_pemko_50':ppoints2,'titik_terhadap_area':area_points,'area_sekolah_pembanding':area_polys}
    for k,v in layers.items():v.rename(columns={'stratum_N':'stratum_population','stratum_n':'stratum_sample'}).to_file(gpkg,layer=k,driver='GPKG',engine='fiona',index=False)
    for k,v in layers.items():
        with fiona.open(gpkg,layer=k) as q:assert len(q)==len(v) and q.crs.to_epsg()==32647
    # Preserve the distinction from the original evaluation, including the absence of absolute CE90.
    result.update(labels=labels,frame_n=len(eligible),strata=dict(Counter(r['category'] for r in sample)),population_strata=dict(Counter(r['category'] for r in eligible)),census=census)
    output={'parent_run_id':summary['run_id'],'generated_at':datetime.now(timezone.utc).isoformat(),'registry_pages':len(pages),'registry_count':len(ids),'classification':result,'position_relative':pstats|{'frame_n':len(pool),'strata':dict(Counter(r['category'] for r in pairs)),'population_strata':dict(Counter(r['category'] for r in pool)),'moran':pmoran,'census':stats(pool),'ce90_absolute':None,'source':'Geoportal BKAD PENDIDIKAN_PT_50K dan tabel Medan Terkini'},'point_area':{'n':len(areas),'inside':sum(x['inside_or_boundary'] for x in areas),'outside':sum(not x['inside_or_boundary'] for x in areas),'median_distance_m':statistics.median(x['distance_to_area_m'] for x in areas)},'layers':{k:len(v) for k,v in layers.items()},'original_validation':{'classification_n':summary['evaluation']['classification']['n'],'position_n':summary['evaluation']['position']['n']},'limitations':['Klasifikasi hanya berlaku pada poligon sekolah/TK yang terhubung satu-ke-satu ke registri. Kesesuaian jenis lembaga tidak membuktikan footprint, kondisi lapangan, atau seluruh fasilitas. Nama dapat memuat jenjang sehingga pencocokan identitas memiliki keterbatasan.','Pasangan posisi adalah koordinat dari dua produk pemerintah. Asal pengukuran, ketelitian dan titik fisik homolog belum terdokumentasi. RMSE selisih dan P90 empiris bukan RMSE/CE90 akurasi absolut.','Pemeriksaan titik terhadap area hanya mengukur konsistensi spasial lokasi institusi; bukan residual titik homolog.','Tidak ada data atau hasil studi awal yang diubah. Audit tambahan tidak menambah hitungan 17/100 dan 0/50 pada desain awal.']}
    write(D/'ringkasan.json',output)
    (ROOT/'assets/audit-lanjutan.js').write_text('window.GEOMEDAN_AUDIT_LANJUTAN = '+json.dumps(output,ensure_ascii=False,allow_nan=False).replace('</','<\\/')+';\n',encoding='utf-8')
    render(output,pairs,crows)
    print(json.dumps(output,ensure_ascii=False,indent=2))


def render(s,pairs,crows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    p=s['position_relative']; c=s['classification']; a=s['point_area']
    fig,ax=plt.subplots(figsize=(8,3.6));dist=sorted(r['distance_m'] for r in pairs)
    ax.scatter(range(1,len(dist)+1),dist,c='#00645B',s=22);ax.set_yscale('symlog',linthresh=1);ax.axhline(p['median_m'],color='#AC642B',linestyle='--',label='Median');ax.set(xlabel='Pasangan (urut besar selisih)',ylabel='Jarak (m; skala log)',title='50 pasangan koordinat BKAD dan tabel Pemko');ax.legend();fig.tight_layout();fig.savefig(D/'grafik_selisih.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(5.8,4.4));ax.scatter([r['dx_m'] for r in pairs],[r['dy_m'] for r in pairs],c='#247F75',s=18);ax.axhline(0,color='gray',lw=.6);ax.axvline(0,color='gray',lw=.6);ax.set(xlabel='ΔX (m)',ylabel='ΔY (m)',title='Pola selisih koordinat antarsumber');ax.set_aspect('equal',adjustable='datalim');fig.tight_layout();fig.savefig(D/'grafik_residual.png',dpi=160);plt.close(fig)
    boundary=gpd.read_file(CLEAN/'boundary.geojson').to_crs(32647);lines=gpd.read_file(D/'posisi_rel_50.geojson').to_crs(32647);polys=gpd.read_file(D/'klasifikasi_104.geojson').to_crs(32647)
    fig,ax=plt.subplots(figsize=(5.5,6.3));boundary.plot(ax=ax,color='#eaf1ec',edgecolor='#6a8f7f');lines.plot(ax=ax,color='#AC642B',alpha=.7,lw=.8);gpd.read_file(D/'posisi_bkad_50.geojson').to_crs(32647).plot(ax=ax,color='#004B3D',markersize=5);gpd.read_file(D/'posisi_pemko_50.geojson').to_crs(32647).plot(ax=ax,color='#509E9A',markersize=5);ax.set_title('Peta selisih posisi antarsumber');ax.set_axis_off();fig.tight_layout();fig.savefig(D/'peta_selisih.png',dpi=170);plt.close(fig)
    # Compact standalone appendix and combined report; original report stays untouched.
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from pypdf import PdfWriter
    fonts=Path(matplotlib.get_data_path())/'fonts/ttf'
    pdfmetrics.registerFont(TTFont('AuditSans',str(fonts/'DejaVuSans.ttf')));pdfmetrics.registerFont(TTFont('AuditBold',str(fonts/'DejaVuSans-Bold.ttf')))
    pdfmetrics.registerFontFamily('AuditSans',normal='AuditSans',bold='AuditBold',italic='AuditSans',boldItalic='AuditBold')
    st=ParagraphStyle('body',fontName='AuditSans',fontSize=10,leading=15,spaceAfter=8,textColor=colors.HexColor('#163F37'));h=ParagraphStyle('head',parent=st,fontName='AuditBold',fontSize=15,leading=19,spaceBefore=12,spaceAfter=8);t=ParagraphStyle('title',parent=h,fontSize=22,leading=27);sm=ParagraphStyle('small',parent=st,fontSize=8,leading=11,spaceAfter=0)
    from xml.sax.saxutils import escape
    def par(x,style=st):return Paragraph(escape(str(x)),style)
    def tbl(rows,widths):
        z=Table([[par(v,sm) for v in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT');z.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e0ebe4')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#c9d8cf')),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));return z
    def pct(v):return 'Tidak terdefinisi' if v is None else f'{100*v:.2f}%'
    story=[par('Lampiran evaluasi tambahan',t),par('GeoMedan SIG 2.0 | Run asal '+s['parent_run_id']),par('Tujuan dan cakupan',h),par('Pengujian tambahan dilakukan dari arsip data yang sudah dikumpulkan. Desain awal empat kategori tetap dilaporkan terpisah. Audit ini memakai 104 poligon sekolah dan 50 pasangan koordinat produk pemerintah berdasarkan kecocokan identitas, tanpa seleksi berdasarkan nilai kesalahan.'),par('1. Kesesuaian jenis lembaga pada poligon',h),par(f"Kerangka {c['frame_n']} poligon terhubung satu-ke-satu dari registri {s['registry_count']} institusi (63 halaman). Seluruh unit terhubung diperiksa per strata tag OSM (alokasi sensus; seed 42 untuk urutan): {c['strata']}. Tag school dibandingkan dengan SD/SMP/SMA/SMK dan jenjang ekuivalen; kindergarten dibandingkan dengan PAUD. Label rujukan berasal dari kolom bentuk pendidikan, bukan dari tag OSM."),par(f"OA {pct(c['oa'])}; Kappa {c['kappa']:.4f}. Ada {c['n']-sum(c['matrix'][i][i] for i in range(len(c['labels'])))} ketidaksesuaian label; PA PAUD {pct(c['pa'][1])}. Hasil bersyarat pada kerangka yang terhubung, bukan keseluruhan fasilitas publik."),tbl([['Referensi / OSM','Sekolah','PAUD','Lainnya']]+[[lab,*row] for lab,row in zip(c['labels'],c['matrix'])],[190,100,100,100]),Spacer(1,8),tbl([['Kelas','PA','UA']]+[[lab,pct(pa),pct(ua)] for lab,pa,ua in zip(c['labels'],c['pa'],c['ua'])],[230,130,130]),par('Sumber: registri Kemendikdasmen, OSM dan kamus tag OSM. Setiap baris memiliki NPSN, URL sumber, arsip dan SHA-256. Identitas institusi yang cocok tidak membuktikan ketepatan batas atau aktivitas saat ini.')]
    story += [PageBreak(),par('2. Konsistensi posisi antarsumber',t),par(f"Dari {p['frame_n']} institusi dengan pasangan koordinat tidak ambigu, 50 dipilih secara berstrata menurut bentuk pendidikan (seed 42). Koordinat BKAD dari shapefile Geoportal dan koordinat tabel Pemko dicocokkan menggunakan NPSN/nama unik. Tidak ada pemotongan berdasarkan besar jarak. Selisih dihitung dalam EPSG:32647 (tabel Pemko dikurangi BKAD)."),tbl([['Ukuran','Hasil'],['RMSE selisih X',f"{p['rmse_x']:.2f} m"],['RMSE selisih Y',f"{p['rmse_y']:.2f} m"],['RMSE selisih 2D',f"{p['rmse_2d']:.2f} m"],['Median / P90 empiris',f"{p['median_m']:.2f} / {p['p90_empirical']:.2f} m"],['Rata-rata ΔX / ΔY',f"{p['mean_dx']:.2f} / {p['mean_dy']:.2f} m"],['Moran I (eksploratif)',f"{p['moran']['i']:.4f}; p={p['moran']['p_value']:.3f}"],['CE90 akurasi absolut','Belum dapat dihitung secara sah']],[240,250]),Spacer(1,12),Image(str(D/'grafik_selisih.png'),width=490,height=220),par('Catatan: kedua sumber belum terbukti mempunyai ketelitian atau definisi titik fisik homolog yang terdokumentasi. RMSE di atas adalah akar rerata kuadrat selisih antarsumber; P90 bukan CE90 akurasi. Tidak ada dasar menentukan sumber yang keliru.')]
    story += [PageBreak(),par('3. Peta dan interpretasi',t),Image(str(D/'peta_selisih.png'),width=275,height=315),par('Garis cokelat menghubungkan koordinat yang tercatat pada dua produk resmi; titik hijau tua = BKAD, hijau muda = tabel Pemko. Sebagian titik mungkin berada di luar batas karena perbedaan pencatatan.'),par(f"Uji terkait GeoMedan: {a['n']} poligon sekolah memiliki koordinat instansi yang dapat dicocokkan; {a['inside']} berada di dalam/di batas poligon OSM, {a['outside']} berada di luar. Jarak minimum ke area bukan RMSE titik homolog."),par('4. Status checklist dan tindak lanjut',h),par('Sampling tambahan 104 poligon dan 50 pasangan titik serta perhitungan metrik kesesuaian tersedia. Uji akurasi absolut desain awal masih 17/100 label dan 0/50 titik homolog. CE90, kesalahan absolut, penelaahan semantik overlap/duplikasi, serta presisi lapangan tetap belum lengkap. Untuk memenuhi secara literal, diperlukan rujukan posisi yang terverifikasi atau persetujuan dosen mengenai pembandingan relatif.'),par('Bukti: outputs/audit_lanjutan/ (CSV, GeoJSON, ringkasan, grafik), qgis/audit-lanjutan.gpkg, dan scripts/audit_lanjutan.py. GeoPackage tambahan diperiksa dengan Fiona; proyek QGIS asli tidak diubah.')]
    def footer(canvas,doc):canvas.setFont('AuditSans',8);canvas.setFillColor(colors.HexColor('#566D66'));canvas.drawString(42,24,'GeoMedan SIG 2.0 | Audit tambahan');canvas.drawRightString(A4[0]-42,24,str(doc.page))
    SimpleDocTemplate(str(D/'lampiran_evaluasi.pdf'),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=38,bottomMargin=36).build(story,onFirstPage=footer,onLaterPages=footer)
    writer=PdfWriter();writer.append(str(OUT/'laporan.pdf'));writer.append(str(D/'lampiran_evaluasi.pdf'));writer.write(str(OUT/'laporan_lengkap.pdf'));writer.close()

if __name__=='__main__':main()
