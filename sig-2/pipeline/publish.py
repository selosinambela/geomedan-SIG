"""One summary powers the web, report and graphics."""
import json
from collections import Counter
from .config import ROOT, OUT, CLEAN, REF, CATEGORIES, COLORS, THRESHOLDS
from .acquire import save_json

def checklist(summary):
    e = summary['evaluation']
    return [
        {'item': 'Kriteria dan toleransi', 'status': 'Terdokumentasi', 'evidence': 'Kriteria tujuh dimensi tersedia. Presisi 1 m dan jendela waktu 12 bulan adalah usulan operasional studi, bukan standar resmi yang disahkan.'},
        {'item': 'Sampling 50 titik + 100 poligon', 'status': 'Tersedia' if e['sampling']['point_count'] >= 50 and e['sampling']['polygon_count'] >= 100 else 'Belum cukup', 'evidence': f"{e['sampling']['point_count']} titik asli dan {e['sampling']['polygon_count']} poligon asli; seed 42; titik homolog perlu ditinjau."},
        {'item': 'Ground truth independen', 'status': 'Belum selesai', 'evidence': f"{e['classification']['n']}/{e['sampling']['polygon_count']} label poligon dan {e['position']['n']}/{e['sampling']['point_count']} pasangan posisi diterima. Kandidat tidak dihitung."},
        {'item': 'RMSE dan CE90', 'status': 'Belum terukur' if not e['position']['n'] else 'Parsial', 'evidence': f"{e['position']['n']} pasangan posisi sah; tanpa pasangan tidak ada nilai aktual."},
        {'item': 'OA, PA, UA dan Kappa', 'status': 'Belum tervalidasi' if not e['classification']['n'] else 'Parsial', 'evidence': f"{e['classification']['n']} label ditelaah; statistik hanya mendeskripsikan subset. Kelengkapan bukti dan bias nonrespons membatasi inferensi."},
        {'item': 'Completeness dan topologi', 'status': 'Sebagian', 'evidence': f"Nama terisi {summary['completeness']['name_ratio_pct']:.2f}% (ambang 95%); {summary['topology']['overlap_candidates']} kandidat overlap. Gap tidak berlaku pada fasilitas diskret."},
        {'item': 'Bias dan korelasi spasial', 'status': 'Belum terukur' if not e['position']['n'] else 'Parsial', 'evidence': 'Tanpa pasangan posisi homolog tidak ada residual, bias, interval ataupun Moran I aktual.'},
        {'item': 'Tabel, grafik dan peta', 'status': 'Sebagian', 'evidence': 'Sebaran dan hasil QA aktual tersedia; peta error posisi belum dapat diisi tanpa referensi.'},
        {'item': 'Keterbatasan dan rekomendasi', 'status': 'Tersedia', 'evidence': 'Dicatat di laporan, metadata, dan situs berdasarkan kondisi aktual.'},
        {'item': 'Laporan, metadata dan publikasi', 'status': 'Sebagian', 'evidence': 'Laporan, QGIS, metadata, website dan paket Pages tersedia lokal; publikasi daring belum diverifikasi.'},
    ]

def charts(summary, records, boundary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    counts = summary['counts']['categories']
    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars = ax.barh(CATEGORIES[::-1], [counts[c] for c in CATEGORIES[::-1]], color=COLORS[::-1])
    ax.bar_label(bars, padding=6)
    ax.set_xlabel('Objek OSM setelah clipping dan pemeriksaan')
    ax.set_title('Fasilitas yang terpetakan di Kota Medan', loc='left', pad=18)
    ax.set_xlim(0, max(counts.values())*1.18)
    fig.tight_layout()
    fig.savefig(OUT / 'charts' / 'komposisi.svg')
    fig.savefig(OUT / 'charts' / 'komposisi.png', dpi=180)
    plt.close(fig)
    coverage=summary['evaluation']['coverage_by_category']
    fig, ax = plt.subplots(figsize=(8, 3.2))
    categories=CATEGORIES[::-1]
    selected=[coverage[k]['classification']['selected'] for k in categories]
    reviewed=[coverage[k]['classification']['accepted'] for k in categories]
    ax.barh(categories,selected,color='#e0ebe4')
    ax.barh(categories,reviewed,color='#007F73')
    for i,(n,m) in enumerate(zip(reviewed,selected)):
        ax.text(m+.5,i,f'{n}/{m}',va='center')
    ax.set_xlim(0,max(selected)*1.2)
    ax.set_xlabel('Label dokumen diterima / poligon sampel')
    ax.set_title('Cakupan validasi per kategori',loc='left')
    fig.tight_layout()
    fig.savefig(OUT/'charts'/'cakupan_referensi.png',dpi=180)
    plt.close(fig)
    school=summary.get('school_audit')
    if school and school['agreement_m']['n']:
        import csv
        with (OUT/'school_agreement_pairs.csv').open(encoding='utf-8-sig',newline='') as stream:
            pairs=sorted((r for r in csv.DictReader(stream) if r['used_in_agreement']=='True'),key=lambda r:float(r['distance_m']))
        fig, ax=plt.subplots(figsize=(7,3.2))
        for source, color in [('BKAD','#007F73'),('Tabel Pemko','#4A6491')]:
            xs,ys=zip(*[(i+1,float(r['distance_m'])) for i,r in enumerate(pairs) if r['group']==source]) if any(r['group']==source for r in pairs) else ([],[])
            ax.scatter(xs,ys,color=color,label=source)
        ax.set_yscale('symlog',linthresh=1)
        ax.set_title('Selisih titik sekolah antarsumber',loc='left')
        ax.set_xlabel('Pasangan diurutkan menurut besar selisih')
        ax.set_ylabel('Jarak (m; skala log)')
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(OUT/'charts'/'selisih_sekolah.png',dpi=165)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 9))
    from shapely.geometry import shape
    bg = shape(boundary['geometry'])
    for poly in ([bg] if bg.geom_type == 'Polygon' else bg.geoms):
        x, y = poly.exterior.xy
        ax.fill(x, y, facecolor='#f0f6f3', edgecolor='#004B3D', linewidth=.8)
    for category, color in zip(CATEGORIES, COLORS):
        subset = [r for r in records if r['category'] == category]
        for r in subset:
            geom = r['geometry']
            if geom.geom_type in ['Polygon', 'MultiPolygon']:
                for p in ([geom] if geom.geom_type == 'Polygon' else geom.geoms):
                    ax.fill(*p.exterior.xy, facecolor=color, edgecolor=color, alpha=.5, linewidth=.3)
            elif geom.geom_type == 'LineString':
                ax.plot(*geom.xy, color=color, linewidth=.6)
        pts = [r['geometry'] for r in subset if r['geometry_type'] == 'Point']
        ax.scatter([p.x for p in pts], [p.y for p in pts], s=9, color=color, label=category, alpha=.8)
    ax.set_aspect('equal')
    ax.set_xlabel('Bujur (EPSG:4326)')
    ax.set_ylabel('Lintang')
    ax.set_title('Sebaran fasilitas aktual · referensi independen belum lengkap', fontsize=11)
    ax.legend(loc='upper left', frameon=False)
    fig.text(.1, .02, '© OpenStreetMap contributors · ODbL | Batas administratif OSM', fontsize=9)
    fig.savefig(OUT / 'charts' / 'sebaran.png', dpi=180, bbox_inches='tight')
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 5))
    residuals = summary['evaluation']['residuals']
    if residuals:
        ax.scatter([r['dx_m'] for r in residuals], [r['dy_m'] for r in residuals], color='#007F73')
        ax.axhline(0, color='#888', linewidth=.5)
        ax.axvline(0, color='#888', linewidth=.5)
        ax.set_aspect('equal', adjustable='datalim')
        ax.set_xlabel('dx referensi − OSM (m)')
        ax.set_ylabel('dy referensi − OSM (m)')
    else:
        ax.text(.5, .5, 'Belum ada pasangan koordinat tervalidasi.\nResidual dan peta error belum dapat disimpulkan.', ha='center', va='center', transform=ax.transAxes)
        ax.set_axis_off()
    ax.set_title('Status analisis residual')
    fig.tight_layout()
    fig.savefig(OUT / 'charts' / 'residual.svg')
    fig.savefig(OUT / 'charts' / 'residual.png', dpi=160)
    plt.close(fig)

def write_report(summary):
    c, e, t, a = summary['counts'], summary['evaluation'], summary['topology'], summary['completeness']
    fmt = lambda value: 'Belum tervalidasi' if value is None else f'{value:.6f}'
    lines = [
        '# GeoMedan SIG 2.0', '', '## Evaluasi Akurasi dan Kualitas Data Spasial Fasilitas Publik Kota Medan', '',
        'Vaidon Shello Sinambela · NIM 241712052', '',
        f"Dibangun: {summary['generated_at']}. Run ID: `{summary['run_id']}`.", '',
        '**Status: evaluasi struktural tersedia; akurasi terhadap ground truth belum selesai.**', '',
        '## Data dan ruang lingkup', '',
        f"Dataset utama berisi **{c['total']} objek nyata OSM**, bukan 31 objek proyek awal. Sumber diambil ulang menggunakan query yang disimpan bersama data mentah.",
        f"Geometri: {c['points']} titik; {c['polygons']} area (termasuk {c['multipolygons']} MultiPolygon); {c['lines']} garis.",
        f"Batas: {summary['boundary']['source_url']} (admin_level={summary['boundary']['admin_level']}); luas planar UTM {summary['boundary']['area_km2']:.3f} km².",
        'Batas administratif berasal dari OSM dan valid secara geometri, tetapi belum disahkan terhadap batas Pemko/BIG. Dataset menunjukkan objek terpetakan, bukan inventaris lengkap seluruh fasilitas.', '',
        '|Kategori|Objek|', '|---|---:|', *[f'|{k}|{v}|' for k,v in c['categories'].items()], '',
        '## Kategori operasional', '',
        'Pendidikan: sekolah, TK, perguruan tinggi. Kesehatan: rumah sakit, klinik, praktik dokter/dokter gigi, farmasi. Transportasi: terminal, stasiun, halte, platform, fasilitas ferry dan aerodrome/terminal. Ruang terbuka: taman, kebun bertag leisure=garden, tempat bermain, recreation_ground dan plaza. Akses publik tidak diasumsikan bila tag access tidak ada; fasilitas swasta dapat tercakup. Kamus tag lengkap ada di metadata.', '',
        '## Metode dan pengolahan', '',
        'Unduh node/way/relation dalam bbox batas; rakit geometri asli dan multipolygon dengan lubang; deduplikasi identitas OSM; catat outer member yang terwakili relasi; reproyeksi EPSG:32647; make_valid bila diperlukan; clip terhadap poligon batas. CRS unduhan/GeoJSON EPSG:4326, analisis dan GeoPackage EPSG:32647. Koordinat tidak dibuat atau dipindahkan untuk memenuhi target.',
        f"Dari {c['raw']} objek hasil query, {c['excluded']} dikeluarkan dengan alasan dalam processing_exclusions.json. Geometri sumber invalid yang ditemukan: {summary['raw_invalid']}; geometri bersih invalid: {t['invalid_clean']}.", '',
        f"Sampling seed {e['sampling']['seed']}: {e['sampling']['point_count']} titik OSM asli dan {e['sampling']['polygon_count']} poligon asli. Alokasi mendekati merata per kategori; N_h, n_h, probabilitas inklusi tercantum dalam samples.csv. Sampel posisi harus disahkan sebagai titik fisik homolog. Tidak mengganti kekurangan area dengan buffer sintetis.", '',
        '## Kriteria dan toleransi', '',
        f"Contoh ambang materi: OA ≥ {THRESHOLDS['oa_pct']}%; Kappa ≥ {THRESHOLDS['kappa']}; CE90 ≤ {THRESHOLDS['ce90_m']} m untuk contoh skala 1:{THRESHOLDS['map_scale']} (0,5 mm × skala). Completeness ≥95% per atribut wajib; geometri invalid target 0. Ambang ini usulan desain studi, bukan sertifikasi OSM. Protokol presisi dan kemutakhiran tercantum pada audit tujuh dimensi; bukti pengukuran dan kondisi lapangan belum lengkap.", '',
        '## Referensi independen dan gerbang bukti', '',
        f"Referensi diajukan: {e['references']['submitted']}; diterima: {e['references']['accepted']}; ditolak: {e['references']['rejected']}. Registri portal adalah kandidat sumber, bukan ground truth yang telah disahkan. Dua unduhan OSM tidak independen.",
        'Pengisian observations.csv memerlukan sumber, tanggal, bukti kecocokan objek/tahun, independensi, penelaah dan keputusan. Untuk posisi, wajib titik fisik homolog dan ketelitian referensi lebih baik dari toleransi. Pengisian formulir tidak menggantikan penelaahan ilmiah.', '',
        '## Hasil klasifikasi', '',
        f"N={e['classification']['n']}; OA={fmt(e['classification']['oa'])}; Kappa={fmt(e['classification']['kappa'])}.",
        'Baris matriks adalah referensi, kolom OSM. OA=Σdiagonal/N; PA=diagonal/total baris; UA=diagonal/total kolom; Pe=Σ(row×column)/N²; Kappa=(OA−Pe)/(1−Pe). Penyebut nol menghasilkan null. Subset yang dapat dicocokkan memihak fasilitas bernama dan tercatat; OA, PA, UA dan Kappa subset tidak membuktikan lulus ambang.', '',
        '|Kelas referensi|Label diterima / sampel OSM|PA subset|UA subset|', '|---|---|---|---|',
        *[f"|{label}|{e['coverage_by_category'][label]['classification']['accepted']}/{e['coverage_by_category'][label]['classification']['selected']}|{fmt(e['classification']['pa'][i])}|{fmt(e['classification']['ua'][i])}|" for i,label in enumerate(CATEGORIES)], '',
        '|Referensi / OSM|'+ '|'.join(e['classification_labels'])+'|', '|---|'+'---|'*len(e['classification_labels']),
        *['|'+label+'|'+'|'.join(map(str,row))+'|' for label,row in zip(e['classification_labels'],e['classification']['matrix'])], '',
        '## Hasil posisi dan bias', '',
        f"N={e['position']['n']}; RMSE X={fmt(e['position']['rmse_x'])}; Y={fmt(e['position']['rmse_y'])}; 2D={fmt(e['position']['rmse_2d'])}; CE90={fmt(e['position']['ce90_estimate'])} m.",
        'dx/dy=referensi−OSM dalam meter UTM. RMSE_x=√mean(dx²); RMSE_y=√mean(dy²); RMSE_2D=√(RMSE_x²+RMSE_y²). CE90=1,5175×RMSE_2D mengasumsikan normal sirkular tanpa bias; P90 empiris memakai nearest rank. CI mean memakai Student t (asumsi observasi independen dan mean mendekati normal). Moran I memakai 4-NN simetris, bobot biner dan 999 permutasi, seed 42; hasil eksploratif dipengaruhi desain sampel.', '',
        '## Kelengkapan dan topologi', '',
        f"Atribut wajib sumber: name dan minimal satu tag kategori. Terisi {a['filled']}/{a['expected']} = **{a['ratio_pct']:.2f}%**; nama kosong {a['name_missing']}. Ini kelengkapan atribut, bukan kelengkapan jumlah fasilitas.",
        f"Overlap >1 m²: {t['overlap_candidates']} pasangan kandidat ({t['same_category_overlaps']} kategori sama); area <1 m²: {t['sliver_candidates']} kandidat; kelompok geometri identik: {t['duplicate_geometry_groups']}. Kandidat belum otomatis error, karena fasilitas dapat tersarang di kompleks yang sama. Gap tidak berlaku pada layer fasilitas diskret. Tidak menghapus duplikasi geometris antar-ID tanpa keputusan identitas fasilitas.", '',
        '## Audit tujuh dimensi', '', '|Dimensi|Status|Bukti|', '|---|---|---|',
        *[f"|{d['dimension']}|{d['status']}|{d['evidence']}|" for d in summary['audit']], '',
        'Skor audit gabungan tidak dihitung ketika bukti dimensi belum lengkap. Bobot materi: akurasi 25%, kelengkapan 20%, konsistensi 15%, validitas 15%, presisi 10%, kemutakhiran 10%, keunikan 5%.', '',
        '## Checklist dosen', '', '|Butir|Status|Bukti|', '|---|---|---|',
        *[f"|{d['item']}|{d['status']}|{d['evidence']}|" for d in summary['checklist']], '',
        '## Keterbatasan', '', *['- '+line for line in summary['limitations']], '',
        '## Rekomendasi', '', *['- '+line for line in summary['recommendations']], '',
        '## Reproduksi dan publikasi', '',
        'Jalankan `powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1 -Offline`. Snapshot OSM dibekukan dan diperiksa dengan SHA-256. Semua angka berasal dari outputs/summary.json. Buka qgis/GeoMedan-SIG-2.qgz. Situs statis tersedia di index.html; scripts/build-site.mjs menyusun dist untuk GitHub Pages. Laporan ini tidak mengklaim situs telah dipublikasikan.', '',
        '## Sumber', '',
        '- OpenStreetMap contributors, ODbL: https://www.openstreetmap.org/copyright',
        '- Proyek asal: https://github.com/selosinambela/geomedan-SIG',
        '- QGIS 3.44 PyQGIS: https://docs.qgis.org/3.44/en/docs/pyqgis_developer_cookbook/',
        '- Materi 13–14, Dr. Syahriol Sitorus, M.IT: checklist Proyek Tahap 2 dari lampiran lokal.',
        '- Referensi instansi dan status akses: data/references/registry.json; bukti tambahan: docs/REFERENSI.md.',
    ]
    from .report_details import sections
    lines += sections(summary)
    (OUT / 'laporan.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    from .report_pdf import render_report
    render_report(lines, summary)

def publish(summary, records, boundary, collection):
    summary['checklist'] = checklist(summary)
    save_json(OUT / 'summary.json', summary)
    charts(summary, records, boundary)
    write_report(summary)
    bundle = {'summary': summary, 'facilities': collection, 'boundary': {'type': 'FeatureCollection', 'features': [boundary]}}
    for name in ['topology_overlaps','boundary_reference']:
        path=CLEAN/(name+'.geojson')
        if path.exists():bundle[name]=json.loads(path.read_text(encoding='utf-8'))
    evidence = REF / 'official_evidence.json'
    if evidence.exists():
        bundle['official_evidence'] = json.loads(evidence.read_text(encoding='utf-8'))
    # JSON-as-JS allows double-click preview while keeping all computation in the pipeline.
    (ROOT / 'assets' / 'research-data.js').write_text('window.GEOMEDAN_DATA = '+json.dumps(bundle, ensure_ascii=False, allow_nan=False).replace('</', '<\\/')+';\n', encoding='utf-8')
