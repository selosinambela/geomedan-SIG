"""Publish one set of final findings as metadata, website data, Markdown and PDF."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from matplotlib import get_data_path
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

from pipeline.config import OUT, ROOT
from scripts.finalize_study import AUDIT, DEST, digest, save

REPORT = OUT/'laporan_final.pdf'
DOC = ROOT/'docs'/'FINALISASI.md'


def pct(v):
    return '—' if v is None else f'{v:.2%}'


def format_findings(s):
    c = s['classification']['census']
    sample = s['classification']['srs100']
    p = s['position_relative']
    m = p['statistics']
    q = s['quality']
    dup = q['duplicate_review']
    over = q['overlap_review']
    baseline = s['baseline']
    threshold = s['thresholds']
    esri = s['imagery']['esri'][0]
    assert all(r['gsd_m']==esri['gsd_m'] and r['metadata_accuracy_m']==esri['metadata_accuracy_m'] for r in s['imagery']['esri'])
    assert q['feature_count_before']==q['feature_count_after']
    assert q['overlap_candidates_before_after'][0]==q['overlap_candidates_before_after'][1]
    score = f'OA {pct(c["oa"])}; Kappa {c["kappa"]:.4f}'
    positional = f'RMSE selisih X/Y/2D {m["rmse_x"]:.2f} / {m["rmse_y"]:.2f} / {m["rmse_2d"]:.2f} m; median {m["median_m"]:.2f} m; P90 {m["p90_empirical"]:.2f} m.'
    correction = f'{len(q["registry_groups"])} kelompok NPSN menurunkan jumlah kunci analisis dari {q["analysis_keys_before"]} ke {q["analysis_keys_after"]}; 921 fitur/geometri asli tetap.'
    imagery = f'BIG FU 2011 dan CTSRT SUMUT2 (2013–2019) masing-masing memberi raster berisi data di 3 lokasi uji, tetapi data ketelitian horizontal independen untuk petak itu tidak ditemukan pada metadata yang diperiksa. Esri/Vantor: 22 Juli 2025, piksel {esri["gsd_m"]:.2f} m, kolom akurasi sumber {esri["metadata_accuracy_m"]:.2f} m di tiga lokasi. Nilai ini bukan CE90 hasil studi dan tidak menunjukkan kelayakan referensi untuk ambang studi {threshold["ce90_m"]:.1f} m.'
    checks = [
        ('Kriteria dan toleransi', 'Selesai', 'Tujuh dimensi; CE90 ≤2,5 m pada 1:5.000, OA ≥85%, Kappa ≥0,80 dan nama/tag wajib ≥95%.'),
        ('Sampling berstrata', 'Selesai (desain)', 'Desain awal 50 titik dan 100 poligon. Tambahan: acak 100 dari 104 poligon terhubung (95 sekolah, 5 PAUD; seed 42), serta 50 pasangan SD/SMP untuk posisi relatif. Pemenuhan referensi terpisah.'),
        ('Ground truth', 'Parsial', f'Desain awal {baseline["labels"]}/100 label dan {baseline["position"]}/50 titik homolog. Registri memberi label institusi; verifikasi citra belum memberi titik kontrol yang memenuhi syarat.'),
        ('RMSE dan CE90 posisi', 'Belum selesai (absolut)', positional+' CE90 absolut tidak dihitung; ambang skala tidak dapat diuji.'),
        ('OA, PA, UA dan Kappa', 'Selesai (terbatas)', f'{c["n"]} poligon terhubung: {score}; tabel PA/UA per kelas tersedia. Bukan akurasi semua fasilitas.'),
        ('Completeness dan topologi', 'Sebagian', f'Nama {q["name_pct"]:.2f}%, tag {q["tag_pct"]:.0f}%. Invalid/sliver 0; 40 overlap. {correction}'),
        ('Bias dan korelasi spasial', 'Selesai relatif', 'Plot, pergeseran bertanda dan Moran I per sumbu/magnitudo tersedia untuk 50 pasangan; bias absolut belum diketahui.'),
        ('Visualisasi hasil', 'Selesai relatif', 'Matriks, grafik residual, peta selisih dan proyek QGIS terpadu; peta galat absolut belum tersedia.'),
        ('Keterbatasan dan rekomendasi', 'Selesai', 'Ketidakpastian sumber, seleksi registri, ketelitian referensi, dan tindakan koreksi dicatat.'),
        ('Laporan dan live demo', 'Siap lokal', 'PDF, metadata, README, QGIS, demo lokal, paket ZIP dan build Pages. URL publik hasil ini belum diverifikasi.'),
    ]
    omitted = (c['n']-sum(c['matrix'][i][i] for i in range(len(c['matrix'])))) - (sample['n']-sum(sample['matrix'][i][i] for i in range(len(sample['matrix']))))
    s['classification']['mismatches_outside_sample'] = omitted
    cls = [f'Snapshot 921 objek dipertahankan. Klasifikasi tambahan menilai jenis institusi sekolah/TK (bukan tapak) menggunakan 63 halaman resmi Dapodik, {s["classification"]["census"]["frame_n"]} poligon terhubung satu-ke-satu. Cakupan terhadap 276 poligon sekolah/TK: {c["n"]/276:.2%}; sisanya tidak dinilai, bukan dinyatakan salah.',
           f'Sampel acak berstrata 100: OA {pct(sample["oa"])}, Kappa {sample["kappa"]:.4f}; statistik mentah sampel, bukan estimasi semua sekolah di kota. Sensus kerangka terhubung: {score}; Kedua hasil melewati ambang secara deskriptif. Sebanyak {omitted} ketidaksesuaian berada di empat unit yang tidak terpilih; OA sampel tidak menggantikan hasil 104.',
           'Dua label turunan institusi diisi dari registri: TK Santo Yoseph Medan dan Bharlind School. Tidak mengubah tag OSM atau fungsi kompleks. Ketidaksesuaian label terhadap registri yang sama turun 2 → 0 secara konstruksi; ini bukan validasi pascakoreksi independen.']
    bias = [positional, f'Rata-rata ΔX/ΔY {m["mean_dx"]:.2f} / {m["mean_dy"]:.2f} m (Pemko − BKAD); besar vektor {m["bias_m"]:.2f} m. Median bertanda {p["median_dx"]:.2f} / {p["median_dy"]:.2f} m. Tiga selisih terbesar menyumbang {p["three_largest_squared_distance_share"]:.1%} jumlah kuadrat; RMSE 2D sensus 61 pasangan {p["census_rmse_2d"]:.2f} m. Tidak ada outlier yang dibuang.',
            'Moran I (999 permutasi, 4-NN simetris): '+ '; '.join(f'{axis} {a["i"]:.4f} (p={a["p_value"]:.3f})' for axis,a in p['moran_by_axis'].items())+'. Uji eksploratif; ambang Bonferroni α=0,0167. Ini ketidaksepakatan antarsumber, bukan kesalahan salah satu sumber.',
            'Sumber alternatif tidak setara dengan titik fisik homolog: BKAD 1:50.000 serta koordinat Pemko tidak mencatat titik fisik yang diukur. Desain posisi yang layak berikutnya ialah objek stabil dengan titik berdefinisi tunggal (mis. simpang jalan sebidang), sampel acak berstrata kecamatan/tipe, referensi ortho dengan laporan uji independen dan bukti kondisi tetap. Jangan mencocokkan centroid dengan titik GPS yang tidak sepadan.']
    quality = [f'{correction} Dari 50 kandidat duplikasi, {dup.get("identitas_sama",0)} pasangan punya nama unik yang menunjuk NPSN sama dan {dup.get("tertahan",0)} belum diputuskan. Satu NPSN dapat memiliki beberapa bagian bangunan yang sah. Angka {q["analysis_keys_after"]} bukan sensus institusi unik.',
               f'Overlap >1 m²: 40 sebelum → 40 sesudah. Dari 40, {over.get("identitas_berbeda",0)} pasangan mempunyai NPSN berbeda (SMA/SMP Santo Thomas); identitas berbeda tidak membuktikan batasnya benar. {over.get("tertahan",0)} belum diputuskan. Sliver <1 m²: 0 → 0. Geometri invalid: 0 → 0. Geometri identik: 0. {q["gap"]}',
               f'Nama sumber {q["name_before_after"][0]}/921 → {q["name_before_after"][1]}/921 ({q["name_pct"]:.2f}%, belum 95%); kategori {q["tag_pct"]:.0f}%. Isian nama yang belum punya bukti tidak direka. Daftar fasilitas nyata tidak cukup lengkap sebagai denominator kelengkapan inventaris.']
    sections = [('Sumber rujukan dan keputusan kelayakan', [imagery,
        'Metadata katalog/raster, koordinat uji, ukuran chip, cap waktu dan SHA-256 dicatat. Tiga lokasi membuktikan akses lokal ke citra, bukan cakupan kota, verifikasi absolut atau independensi pemetaan OSM. Raster tidak didistribusikan. Portal BKAD/Pemko, 63 arsip pendidikan dan dokumen instansi digunakan sesuai jenis bukti.']),
        ('Klasifikasi institusi berstrata', cls), ('Selisih, bias dan pola spasial', bias),
        ('Kelengkapan, topologi dan tindakan', quality)]
    metrics = [[label, pct(pa), pct(ua)] for label,pa,ua in zip(c['labels'],c['pa'],c['ua'])]
    sample_matrix = [[label, *map(str,row)] for label,row in zip(c['labels'],sample['matrix'])]
    return sections, checks, metrics, sample_matrix


def publish(s):
    sections, checks, metrics, sample_matrix = format_findings(s)
    s['checklist'] = [dict(item=item,status=status,evidence=evidence) for item,status,evidence in checks]
    s['rubric'] = {'desain':20, 'metrik':25, 'interpretasi_tindakan':25, 'visualisasi':15, 'dokumentasi_publikasi':15}
    s['metadata'] = {'baseline': 'outputs/metadata.json', 'crs_analysis':'EPSG:32647',
                     'absolute_decision':'Tidak dapat dinilai', 'original_study_unchanged': True}
    figures = [('grafik_residual.png', 'Grafik residual relatif'), ('peta_selisih.png', 'Peta selisih relatif')]
    links = [('PDF final', '../outputs/laporan_final.pdf'), ('QGIS final', '../qgis/GeoMedan-Final.qgz'),
             ('Metadata final', '../outputs/finalisasi/metadata.json'),
             ('Bukti pemeriksaan citra', '../data/references/imagery_screening.json'),
             ('Keputusan semua pasangan', '../outputs/finalisasi/keputusan_pasangan.csv'),
             ('Klasifikasi berstrata 100', '../outputs/finalisasi/klasifikasi_sampel_100.csv')]
    md = ['# Finalisasi GeoMedan SIG 2.0 — Proyek Tahap 2', '', f'Run asal: {s["parent_run_id"]}.',
          '', ', '.join(f'[{label}]({path})' for label,path in links)+'.', '']
    font_dir = Path(get_data_path())/'fonts'/'ttf'
    pdfmetrics.registerFont(TTFont('FinalSans', str(font_dir/'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('FinalBold', str(font_dir/'DejaVuSans-Bold.ttf')))
    body = ParagraphStyle('body', fontName='FinalSans',fontSize=9.5,leading=14,spaceAfter=7)
    heading = ParagraphStyle('heading',parent=body,fontName='FinalBold',fontSize=13,leading=17,spaceBefore=12,keepWithNext=True,textColor=colors.HexColor('#004B3D'))
    table_style = ParagraphStyle('table',parent=body,fontSize=8.2,leading=11,spaceAfter=0)
    par = lambda v, style=body: Paragraph(escape(str(v)),style)
    story = [par('Finalisasi GeoMedan SIG 2.0 — Proyek Tahap 2',heading),par(f'Run asal: {s["parent_run_id"]}')]
    for title, paragraphs in sections:
        md.extend([f'## {title}', '', *[p+'\n' for p in paragraphs]])
        story.extend([par(title,heading), *[par(x) for x in paragraphs]])

    def add_table(title, columns, data, widths):
        md.extend([f'## {title}', '', '| '+' | '.join(columns)+' |',
                   '| '+' | '.join(['---']*len(columns))+' |'])
        md.extend('| '+' | '.join(row)+' |' for row in data)
        md.append('')
        table = LongTable([[par(x,table_style) for x in row] for row in [columns,*data]],colWidths=widths,repeatRows=1)
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e0ebe4')),
            ('VALIGN',(0,0),(-1,-1),'TOP'), ('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#c9d8cf'))]))
        story.extend([par(title,heading),table])

    add_table('PA dan UA — sensus 104', ['Kelas','PA','UA'], metrics, [260,100,100])
    add_table('Matriks sampel 100 — baris referensi, kolom OSM',
              ['Kelas','Sekolah','PAUD','Lainnya'], sample_matrix, [230,80,70,80])
    add_table('10 checklist materi 13–14', ['Butir','Status','Bukti'], checks, [113,96,251])
    md.extend(['## Rubrik dosen', '', 'Desain 20%; metrik 25%; interpretasi/tindakan 25%; visualisasi 15%; dokumentasi dan publikasi 15%. Status di atas bukan prediksi nilai.', ''])
    story.extend([par('Rubrik dosen',heading),par(md[-2])])
    md.extend([f'[{label}](../outputs/audit_lanjutan/{file})' for file,label in figures])
    DOC.write_text('\n'.join(md)+'\n',encoding='utf-8')
    appendix = DEST/'lampiran_final.pdf'
    SimpleDocTemplate(str(appendix),pagesize=A4,leftMargin=55,rightMargin=55,
                      topMargin=45,bottomMargin=35,title='GeoMedan SIG 2.0 — Finalisasi').build(story)
    with PdfWriter() as writer:
        writer.append(str(OUT/'laporan_lengkap.pdf'))
        writer.append(str(appendix))
        writer.write(str(REPORT))
    pages = PdfReader(REPORT).pages
    final_text = ' '.join(page.extract_text() for page in pages[-len(PdfReader(appendix).pages):])
    assert '10 checklist materi' in final_text and '8.47' in final_text
    s['report'] = {'file':REPORT.relative_to(ROOT).as_posix(), 'pages':len(pages)}
    save(DEST/'metadata.json',s)
    bundle = ROOT/'assets'/'finalisasi.js'
    bundle.write_text('window.GEOMEDAN_FINAL = '+json.dumps(s,ensure_ascii=False,allow_nan=False).replace('</','<\\/')+';\n',encoding='utf-8')
    files = [*DEST.iterdir(),DOC,REPORT,bundle,ROOT/s['qgis']['name'],ROOT/s['imagery']['source_file']]
    save(DEST/'checksums.json',{p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files) if p.name!='checksums.json'})
