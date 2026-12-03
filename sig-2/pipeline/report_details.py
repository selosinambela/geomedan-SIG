"""Additional findings are derived from the same canonical summary."""
def sections(s):
    a=s['completeness']; q=s['investigation']; e=s['evaluation']; b=q['boundary']
    lines=['## Protokol tujuh dimensi','','Kriteria operasional berikut adalah desain studi yang terbuka untuk penelaahan; bukan klaim sertifikasi standar resmi.','', '|Dimensi|Kriteria|Metode|','|---|---|---|']
    lines += [f"|{v['dimension']}|{v['criterion']}|{v['method']}|" for v in s['quality_protocol']]
    lines += ['', '## Kelengkapan per atribut dan keputusan','','|Atribut|Terisi|Persentase|Keputusan|','|---|---|---|---|']
    lines += [f"|{v['label']}|{v['filled']}/{v['total']}|{v['ratio_pct']:.2f}%|{v['status']}|" for v in a['attributes']]
    lines += ['',a['decision']+'. Gabungan nama dan tag kategori tidak boleh menutupi kekurangan nama. Tag kategori lengkap sebagai akibat seleksi query.',
              '', '## Investigasi topologi dan entitas','',
              f"Seluruh {q['overlap_investigated']} pasangan overlap diperiksa secara geometris: {q['overlap_geometry_relations']}. Keputusan semantik diterima: {q['overlap_semantically_resolved']}.",
              f"Kandidat duplikasi fasilitas: {q['duplicate_candidates']} pasangan. Dasar: nama ternormalisasi sama dan jarak maksimum 100 m, atau node kategori sama di dalam area. Tidak ada objek yang dihapus berdasarkan dugaan ini.",
              f"Audit format/domain atribut: {q['attribute_issue_count']} pelanggaran ditemukan. Pemeriksaan tidak membuktikan kebenaran isi atribut.",
              'Bukti setiap pasangan: outputs/overlap_investigation.csv dan outputs/duplicate_candidates.csv. Kontainmen dapat merupakan kompleks yang sah; perlu keputusan penelaah.',
              '', '## Perbandingan batas resmi','',b['status']]
    if b.get('big_area_km2'):
        lines += [f"Edisi: {b['edition']}. Sumber: {b['source_url']}",
                  f"Luas planar OSM {b['osm_area_km2']:.3f} km²; BIG {b['big_area_km2']:.3f} km²; IoU {100*b['intersection_over_union']:.3f}%; selisih simetris {b['symmetric_difference_km2']:.3f} km².",
                  f"Objek tidak beririsan batas BIG: {len(b['outside_reference_ids'])}; objek memotong batas BIG: {len(b['crossing_reference_ids'])}. Jarak Hausdorff {b['hausdorff_m']:.2f} m.",b['note']]
    search=s.get('reference_search')
    bulk=s.get('bulk_references')
    if bulk:
        screening=bulk['screening']
        pair=bulk.get('pair_review',{})
        lines += ['', '## Akuisisi massal dan penelaahan referensi','',
                  f"Katalog Medan Terkini: {bulk['catalog_datasets']} dataset dan {bulk['catalog_resources']} sumber berkas. Seleksi sekolah/rumah sakit menghasilkan {screening['object_records']} baris nama dari {screening['resources']} berkas tingkat objek, termasuk rekaman berulang. Sebanyak {screening['coordinates_available']} baris memiliki pasangan angka dalam rentang geografis yang masuk akal, dan {screening['coordinate_issues']} baris memiliki masalah kolom/rentang. Angka yang masuk akal bukan bukti ketelitian.",
                  f"Geoportal Kota Medan: {bulk['geometry']['PENDIDIKAN_PT_50K']['features']} titik pendidikan BKAD, skala seri 1:50.000; {bulk['geometry']['RTH_KOTA_MEDAN_AR']['features']} poligon/multipoligon RTH Bappeda. Publikasi 2025 bukan tanggal survei. {bulk['rth_samples_with_intersection']} sampel ruang terbuka beririsan dengan layer RTH; penetapan RTH tidak selalu membuktikan penggunaan aktual.",
                  'Metadata BIG yang ditinjau menunjukkan foto udara Medan 2011 dan mosaik Sumatera/Sumut dengan perekaman 2013–2019. Sumber ini di luar jendela waktu; ukuran piksel tidak sama dengan ketelitian posisi teruji.',
                  f"Tambahan {bulk['reviewed_new_labels']} label dokumen; {bulk['enriched_fields']} isian terpisah pada {bulk['enriched_objects']} objek. Nilai asli OSM tetap utuh. Nama kosong tidak diisi dari kedekatan semata. {pair.get('pairs_with_reference_candidates',0)} pasangan overlap/duplikasi memiliki tautan kandidat; belum ada penghapusan atau keputusan semantik berbasis kandidat saja.",
                  'SDN 064992 berstatus Merger/Tidak Aktif di ODS. Fungsi lahan penerus belum diketahui; sampel ditahan alih-alih dibuang atau dianggap di luar kelas.',
                  bulk['limitation'], bulk['scope_decision'],
                  'Jejak: bulk_acquisition_manifest.csv, bulk_spatial_candidates.csv, rth_sample_candidates.csv, attribute_enrichment_history.csv dan pair_evidence_review.csv.']
    elif search:
        lines += ['', '## Pencarian referensi tambahan','',f"Seluruh {search['sample_count']} sampel masuk daftar tindak lanjut. {search['searched_school_samples']} sampel pendidikan dicari melalui portal resmi Kemendikdasmen; {search['samples_with_candidates']} sampel menghasilkan kandidat pencarian. Kandidat bukan kecocokan yang telah diterima.",search['note']]
    lines += ['', 'Keputusan individu (identitas, metode, tanggal, dokumen, SHA-256 dan alasan) tercatat dalam references_accepted.csv; lihat juga references_rejected.csv untuk catatan yang ditolak.']
    school=s.get('school_audit')
    if school:
        a=school['agreement_m']; m=school['spatial_pattern']; o=school['operator_subset']
        lines += ['', '## Audit tambahan: sekolah Kota Medan','',
                  f"Cakupan register Kemendikdasmen: {school['registry_pages']} halaman; {school['registry_institutions']} NPSN unik. Pencocokan satu-ke-satu dengan nama unik atau NPSN tanpa seleksi jarak: {school['matched'].get('Poligon',0)}/{school['scope'].get('Poligon',0)} area dan {school['matched'].get('Titik',0)}/{school['scope'].get('Titik',0)} titik. Ini kecocokan identitas, bukan validasi batas poligon atau pengganti sampel asli."]
        if a['n']:
            lines += [f"Dari {a['n']} pasangan titik antarsumber, akar rerata kuadrat selisih X/Y/2D = {a['rmse_x']:.2f}/{a['rmse_y']:.2f}/{a['rmse_2d']:.2f} m. Median radial = {a['median_m']:.2f} m; P90 empiris = {a['p90_empirical']:.2f} m. Selisih rata-rata X/Y = {a['mean_dx']:.2f}/{a['mean_dy']:.2f} m. Angka ini mengukur perbedaan representasi, bukan bias absolut OSM."]
        if m.get('i') is not None:
            lines += [f"Moran I magnitudo selisih = {m['i']:.4f} (p permutasi {m['p_value']:.3f}); eksploratif, dengan sumber, lokasi dan periode yang tidak seragam."]
        lines += [f"Atribut negeri/swasta dengan tag operator yang dapat dibandingkan: N={o['n']}; OA={o['oa']}; Kappa={o['kappa']}. Matriks negeri/swasta: {o['matrix']}. Tidak mewakili poligon tanpa tag sebanding.",
                  'CE90 akurasi ditahan: titik fisik homolog, asal posisi, periode pengukuran dan ketelitian referensi tidak dibuktikan. P90 di atas hanya persentil selisih antarsumber.',
                  'Bukti: school_identity_census.json, school_agreement_pairs.csv, school_audit.json dan layer GeoPackage sekolah. Desain: docs/DESAIN-SEKOLAH.md.']
    lines += ['', '## Inferensi sesuai desain sampling','',
              'Estimasi menggunakan N_h/n_h, berbasis jumlah objek, bukan luas. Setiap sampel terpilih harus memiliki referensi diterima sebelum inferensi populasi. Referensi yang hilang tidak dianggap acak. Label di luar ruang lingkup menjadi kelas tambahan dalam matriks, tidak dibuang.',
              '|Evaluasi|Referensi/sampel|Status|','|---|---|---|']
    for label,key in [('Klasifikasi','design_classification'),('Posisi','design_position')]:
        result=e[key]
        lines.append(f"|{label}|{result['validated']}/{result['selected']}|{result['status']}|")
        if result['estimate']:
            lines += ['',str(result['estimate']),str(result['ci95'])]
    lines += ['', 'Interval 95% nonlinear: bootstrap berstrata, 999 replikasi seed 42. Strata sensus dipertahankan tetap; strata lainnya diambil ulang dengan penggantian tanpa koreksi populasi terbatas. Interval aproksimasi dapat degenerat pada strata homogen. OA juga menyertakan SE dan interval normal dengan koreksi populasi terbatas. Bukan jaminan cakupan pada sampel kecil.',
              'CE90 = 1,5175 × RMSE 2D adalah estimasi bersyarat; periksa bias, rasio varians dan Shapiro-Wilk. Tidak signifikan tidak membuktikan normalitas. Korelasi spasial melanggar asumsi independensi sederhana.',
              '', '## Dukungan bukti lokal','',
              'Setiap referensi memerlukan berkas bukti di data/references, checksum SHA-256, sumber/tanggal, penelaah, kesesuaian waktu dan independensi. Survei lokal boleh tanpa URL, dengan metode, instrumen, CRS asli, definisi titik homolog dan definisi ketelitian. Pengambilan sumber resmi tidak otomatis merupakan penerimaan ground truth.',
              '', '## Keputusan kualitas','',
              'Kelengkapan nama belum memenuhi contoh ambang 95%. Akurasi posisi, klasifikasi, presisi dan kemutakhiran belum dapat diputuskan tanpa bukti yang mencukupi. Pemeriksaan kode yang lulus tidak berarti data lulus kualitas ilmiah.', '']
    return lines
