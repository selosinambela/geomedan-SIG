# GeoMedan SIG 2.0

## Evaluasi Akurasi dan Kualitas Data Spasial Fasilitas Publik Kota Medan

Vaidon Shello Sinambela · NIM 241712052

Dibangun: 2026-12-03T04:54:08.573030+00:00. Run ID: `3051aa05f475`.

**Status: evaluasi struktural tersedia; akurasi terhadap ground truth belum selesai.**

## Data dan ruang lingkup

Dataset utama berisi **921 objek nyata OSM**, bukan 31 objek proyek awal. Sumber diambil ulang menggunakan query yang disimpan bersama data mentah.
Geometri: 353 titik; 568 area (termasuk 2 MultiPolygon); 0 garis.
Batas: https://www.openstreetmap.org/relation/8484616 (admin_level=5); luas planar UTM 278.347 km².
Batas administratif berasal dari OSM dan valid secara geometri, tetapi belum disahkan terhadap batas Pemko/BIG. Dataset menunjukkan objek terpetakan, bukan inventaris lengkap seluruh fasilitas.

|Kategori|Objek|
|---|---:|
|Pendidikan|507|
|Kesehatan|288|
|Transportasi|61|
|Ruang Terbuka|65|

## Kategori operasional

Pendidikan: sekolah, TK, perguruan tinggi. Kesehatan: rumah sakit, klinik, praktik dokter/dokter gigi, farmasi. Transportasi: terminal, stasiun, halte, platform, fasilitas ferry dan aerodrome/terminal. Ruang terbuka: taman, kebun bertag leisure=garden, tempat bermain, recreation_ground dan plaza. Akses publik tidak diasumsikan bila tag access tidak ada; fasilitas swasta dapat tercakup. Kamus tag lengkap ada di metadata.

## Metode dan pengolahan

Unduh node/way/relation dalam bbox batas; rakit geometri asli dan multipolygon dengan lubang; deduplikasi identitas OSM; catat outer member yang terwakili relasi; reproyeksi EPSG:32647; make_valid bila diperlukan; clip terhadap poligon batas. CRS unduhan/GeoJSON EPSG:4326, analisis dan GeoPackage EPSG:32647. Koordinat tidak dibuat atau dipindahkan untuk memenuhi target.
Dari 1023 objek hasil query, 102 dikeluarkan dengan alasan dalam processing_exclusions.json. Geometri sumber invalid yang ditemukan: 0; geometri bersih invalid: 0.

Sampling seed 42: 50 titik OSM asli dan 100 poligon asli. Alokasi mendekati merata per kategori; N_h, n_h, probabilitas inklusi tercantum dalam samples.csv. Sampel posisi harus disahkan sebagai titik fisik homolog. Tidak mengganti kekurangan area dengan buffer sintetis.

## Kriteria dan toleransi

Contoh ambang materi: OA ≥ 85%; Kappa ≥ 0.8; CE90 ≤ 2.5 m untuk contoh skala 1:5000 (0,5 mm × skala). Completeness ≥95% per atribut wajib; geometri invalid target 0. Ambang ini usulan desain studi, bukan sertifikasi OSM. Protokol presisi dan kemutakhiran tercantum pada audit tujuh dimensi; bukti pengukuran dan kondisi lapangan belum lengkap.

## Referensi independen dan gerbang bukti

Referensi diajukan: 17; diterima: 17; ditolak: 0. Registri portal adalah kandidat sumber, bukan ground truth yang telah disahkan. Dua unduhan OSM tidak independen.
Pengisian observations.csv memerlukan sumber, tanggal, bukti kecocokan objek/tahun, independensi, penelaah dan keputusan. Untuk posisi, wajib titik fisik homolog dan ketelitian referensi lebih baik dari toleransi. Pengisian formulir tidak menggantikan penelaahan ilmiah.

## Hasil klasifikasi

N=17; OA=1.000000; Kappa=1.000000.
Baris matriks adalah referensi, kolom OSM. OA=Σdiagonal/N; PA=diagonal/total baris; UA=diagonal/total kolom; Pe=Σ(row×column)/N²; Kappa=(OA−Pe)/(1−Pe). Penyebut nol menghasilkan null. Subset yang dapat dicocokkan memihak fasilitas bernama dan tercatat; OA, PA, UA dan Kappa subset tidak membuktikan lulus ambang.

|Kelas referensi|Label diterima / sampel OSM|PA subset|UA subset|
|---|---|---|---|
|Pendidikan|8/30|1.000000|1.000000|
|Kesehatan|6/31|1.000000|1.000000|
|Transportasi|1/9|1.000000|1.000000|
|Ruang Terbuka|2/30|1.000000|1.000000|

|Referensi / OSM|Pendidikan|Kesehatan|Transportasi|Ruang Terbuka|Di luar ruang lingkup|
|---|---|---|---|---|---|
|Pendidikan|8|0|0|0|0|
|Kesehatan|0|6|0|0|0|
|Transportasi|0|0|1|0|0|
|Ruang Terbuka|0|0|0|2|0|
|Di luar ruang lingkup|0|0|0|0|0|

## Hasil posisi dan bias

N=0; RMSE X=Belum tervalidasi; Y=Belum tervalidasi; 2D=Belum tervalidasi; CE90=Belum tervalidasi m.
dx/dy=referensi−OSM dalam meter UTM. RMSE_x=√mean(dx²); RMSE_y=√mean(dy²); RMSE_2D=√(RMSE_x²+RMSE_y²). CE90=1,5175×RMSE_2D mengasumsikan normal sirkular tanpa bias; P90 empiris memakai nearest rank. CI mean memakai Student t (asumsi observasi independen dan mean mendekati normal). Moran I memakai 4-NN simetris, bobot biner dan 999 permutasi, seed 42; hasil eksploratif dipengaruhi desain sampel.

## Kelengkapan dan topologi

Atribut wajib sumber: name dan minimal satu tag kategori. Terisi 1757/1842 = **95.39%**; nama kosong 85. Ini kelengkapan atribut, bukan kelengkapan jumlah fasilitas.
Overlap >1 m²: 40 pasangan kandidat (34 kategori sama); area <1 m²: 0 kandidat; kelompok geometri identik: 0. Kandidat belum otomatis error, karena fasilitas dapat tersarang di kompleks yang sama. Gap tidak berlaku pada layer fasilitas diskret. Tidak menghapus duplikasi geometris antar-ID tanpa keputusan identitas fasilitas.

## Audit tujuh dimensi

|Dimensi|Status|Bukti|
|---|---|---|
|Akurasi|Validasi parsial; cakupan dan asumsi perlu ditinjau|17/100 kelas dan 0/50 posisi diterima. Bukti belum mencukupi untuk keputusan keseluruhan.|
|Kelengkapan|Belum memenuhi per atribut wajib|Nama 90.77%; gabungan 95.39%. Tag kategori lengkap karena seleksi. Inventaris populasi tidak diketahui.|
|Konsistensi|Perlu tinjauan|40 kandidat overlap; gap tidak berlaku.|
|Validitas|Pemeriksaan otomatis selesai|0 geometri invalid; 0 pelanggaran format ID, domain kategori, sumber dan waktu. Bukan pengesahan kebenaran isi.|
|Presisi|Belum diuji|Tidak tersedia pengukuran berulang independen.|
|Ketepatan waktu|Metadata tersedia|Tanggal edit OSM bukan tanggal survei; kesesuaian waktu diperiksa per referensi yang diterima, belum mencakup seluruh sampel.|
|Keunikan|Perlu tinjauan entitas|ID unik; 50 pasangan kandidat berdasarkan nama/jarak atau node di dalam area; tidak dihapus otomatis.|

Skor audit gabungan tidak dihitung ketika bukti dimensi belum lengkap. Bobot materi: akurasi 25%, kelengkapan 20%, konsistensi 15%, validitas 15%, presisi 10%, kemutakhiran 10%, keunikan 5%.

## Checklist dosen

|Butir|Status|Bukti|
|---|---|---|
|Kriteria dan toleransi|Terdokumentasi|Kriteria tujuh dimensi tersedia. Presisi 1 m dan jendela waktu 12 bulan adalah usulan operasional studi, bukan standar resmi yang disahkan.|
|Sampling 50 titik + 100 poligon|Tersedia|50 titik asli dan 100 poligon asli; seed 42; titik homolog perlu ditinjau.|
|Ground truth independen|Belum selesai|17/100 label poligon dan 0/50 pasangan posisi diterima. Kandidat tidak dihitung.|
|RMSE dan CE90|Belum terukur|0 pasangan posisi sah; tanpa pasangan tidak ada nilai aktual.|
|OA, PA, UA dan Kappa|Parsial|17 label ditelaah; statistik hanya mendeskripsikan subset. Kelengkapan bukti dan bias nonrespons membatasi inferensi.|
|Completeness dan topologi|Sebagian|Nama terisi 90.77% (ambang 95%); 40 kandidat overlap. Gap tidak berlaku pada fasilitas diskret.|
|Bias dan korelasi spasial|Belum terukur|Tanpa pasangan posisi homolog tidak ada residual, bias, interval ataupun Moran I aktual.|
|Tabel, grafik dan peta|Sebagian|Sebaran dan hasil QA aktual tersedia; peta error posisi belum dapat diisi tanpa referensi.|
|Keterbatasan dan rekomendasi|Tersedia|Dicatat di laporan, metadata, dan situs berdasarkan kondisi aktual.|
|Laporan, metadata dan publikasi|Sebagian|Laporan, QGIS, metadata, website dan paket Pages tersedia lokal; publikasi daring belum diverifikasi.|

## Keterbatasan

- OSM tidak menjamin seluruh fasilitas telah terpetakan; jumlah objek tidak sama dengan jumlah institusi unik.
- Batas OSM dibandingkan dengan referensi BIG bila tersedia; selisih dicatat tanpa mengganti populasi studi. Perbandingan bukan pengesahan hukum batas.
- Definisi kategori memakai tag OSM; akses publik, operasional dan jenis kepemilikan belum selalu tercatat.
- Referensi independen dengan ketelitian posisi dan tahun yang sesuai belum mencukupi; tidak ada klaim lulus akurasi.
- Sampel berstrata mendekati seimbang; OA tanpa bobot hanya berlaku pada sampel yang divalidasi.
- Overlap dan sliver merupakan kandidat QA. Gap bukan aturan yang sesuai untuk fasilitas diskret.
- Timestamp OSM adalah waktu perubahan basis data, bukan bukti kemutakhiran kondisi lapangan.

## Rekomendasi

- Tinjau batas terhadap data Pemko/BIG serta dokumentasikan versi dan izin penggunaan.
- Verifikasi 100 poligon sampel menggunakan sumber independen dan definisi kelas yang sama.
- Survei atau pilih 50 titik fisik homolog dengan ketelitian referensi diketahui; catat bukti dan tanggal.
- Periksa nama kosong, konflik kategori, pasangan overlap dan kelompok geometri identik sebelum koreksi.
- Terapkan protokol presisi dan ketepatan waktu yang diusulkan, lengkapi bukti referensi, jalankan ulang pipeline, lalu perbarui kesimpulan dan publikasi.

## Reproduksi dan publikasi

Jalankan `powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1 -Offline`. Snapshot OSM dibekukan dan diperiksa dengan SHA-256. Semua angka berasal dari outputs/summary.json. Buka qgis/GeoMedan-SIG-2.qgz. Situs statis tersedia di index.html; scripts/build-site.mjs menyusun dist untuk GitHub Pages. Laporan ini tidak mengklaim situs telah dipublikasikan.

## Sumber

- OpenStreetMap contributors, ODbL: https://www.openstreetmap.org/copyright
- Proyek asal: https://github.com/selosinambela/geomedan-SIG
- QGIS 3.44 PyQGIS: https://docs.qgis.org/3.44/en/docs/pyqgis_developer_cookbook/
- Materi 13–14, Dr. Syahriol Sitorus, M.IT: checklist Proyek Tahap 2 dari lampiran lokal.
- Referensi instansi dan status akses: data/references/registry.json; bukti tambahan: docs/REFERENSI.md.
## Protokol tujuh dimensi

Kriteria operasional berikut adalah desain studi yang terbuka untuk penelaahan; bukan klaim sertifikasi standar resmi.

|Dimensi|Kriteria|Metode|
|---|---|---|
|Akurasi|CE90 ≤2,5 m (bersyarat); OA ≥85%; Kappa ≥0,80|50 titik fisik homolog dan 100 poligon berlabel independen; periksa ketidakpastian dan cakupan referensi|
|Presisi|Usulan studi: SD pengukuran berulang ≤1 m per sumbu|Minimal dua sesi independen pada titik fisik tetap. Batas 1 m memberi CE90 sekitar 2,146 m hanya pada error normal sirkular tanpa bias; presisi tidak membuktikan akurasi|
|Kelengkapan|≥95% pada setiap atribut wajib: nama dan tag kategori|Laporkan setiap atribut serta gabungan; atribut pilihan terpisah; inventaris kota memerlukan denominator resmi|
|Konsistensi|0 overlap/sliver yang dikonfirmasi melanggar aturan layer|Tinjau semua kandidat; kontainmen kampus dapat sah; gap tidak berlaku pada fasilitas diskret|
|Validitas|0 geometri invalid; 0 pelanggaran domain kategori, format ID, sumber dan urutan waktu|GEOS dan pemeriksaan atribut otomatis; kebenaran isi tetap memerlukan referensi|
|Ketepatan waktu|Usulan studi: bukti kondisi dalam 12 bulan dari snapshot, atau bukti eksplisit tidak berubah|Tanggal akses/edit bukan tanggal pengamatan. Catat tanggal pengamatan, perubahan dan alasan temporal_match|
|Keunikan|0 duplikasi entitas yang dikonfirmasi, setelah semua kandidat ditinjau|Cocokkan identitas instansi/alamat, node dan area; simpan keputusan tanpa menghapus data mentah|

## Kelengkapan per atribut dan keputusan

|Atribut|Terisi|Persentase|Keputusan|
|---|---|---|---|
|Nama|836/921|90.77%|Belum memenuhi|
|Tag kategori|921/921|100.00%|Memenuhi|
|Alamat jalan|76/921|8.25%|Deskriptif; bukan syarat wajib|
|Pengelola|30/921|3.26%|Deskriptif; bukan syarat wajib|
|Akses|1/921|0.11%|Deskriptif; bukan syarat wajib|
|Telepon atau website|38/921|4.13%|Deskriptif; bukan syarat wajib|

Belum memenuhi per atribut wajib. Gabungan nama dan tag kategori tidak boleh menutupi kekurangan nama. Tag kategori lengkap sebagai akibat seleksi query.

## Investigasi topologi dan entitas

Seluruh 40 pasangan overlap diperiksa secara geometris: {'containment': 33, 'partial_overlap': 7}. Keputusan semantik diterima: 0.
Kandidat duplikasi fasilitas: 50 pasangan. Dasar: nama ternormalisasi sama dan jarak maksimum 100 m, atau node kategori sama di dalam area. Tidak ada objek yang dihapus berdasarkan dugaan ini.
Audit format/domain atribut: 0 pelanggaran ditemukan. Pemeriksaan tidak membuktikan kebenaran isi atribut.
Bukti setiap pasangan: outputs/overlap_investigation.csv dan outputs/duplicate_candidates.csv. Kontainmen dapat merupakan kompleks yang sah; perlu keputusan penelaah.

## Perbandingan batas resmi

Dibandingkan dengan layanan resmi BIG; tidak merupakan pengesahan hukum batas
Edisi: Geodatabase data batas wilayah administrasi nasional edisi Juni 2026. Sumber: https://geoservices.big.go.id/rbi/rest/services/BATASWILAYAH/BATAS_KABKOTA_AR/MapServer/0/query?where=NAMOBJ+%3D+%27Kota+Medan%27+OR+NAMOBJ+%3D+%27Medan%27&outFields=%2A&returnGeometry=true&outSR=4326&returnZ=false&f=geojson
Luas planar OSM 278.347 km²; BIG 279.025 km²; IoU 99.670%; selisih simetris 0.920 km².
Objek tidak beririsan batas BIG: 0; objek memotong batas BIG: 3. Jarak Hausdorff 471.48 m.
Hausdorff adalah jarak maksimum geometris antarbatas, bukan RMSE/CE90 fasilitas. Snapshot 921 objek tetap dipertahankan.

## Akuisisi massal dan penelaahan referensi

Katalog Medan Terkini: 1239 dataset dan 2986 sumber berkas. Seleksi sekolah/rumah sakit menghasilkan 1402 baris nama dari 38 berkas tingkat objek, termasuk rekaman berulang. Sebanyak 799 baris memiliki pasangan angka dalam rentang geografis yang masuk akal, dan 13 baris memiliki masalah kolom/rentang. Angka yang masuk akal bukan bukti ketelitian.
Geoportal Kota Medan: 260 titik pendidikan BKAD, skala seri 1:50.000; 1074 poligon/multipoligon RTH Bappeda. Publikasi 2025 bukan tanggal survei. 13 sampel ruang terbuka beririsan dengan layer RTH; penetapan RTH tidak selalu membuktikan penggunaan aktual.
Metadata BIG yang ditinjau menunjukkan foto udara Medan 2011 dan mosaik Sumatera/Sumut dengan perekaman 2013–2019. Sumber ini di luar jendela waktu; ukuran piksel tidak sama dengan ketelitian posisi teruji.
Tambahan 16 label dokumen; 29 isian terpisah pada 16 objek. Nilai asli OSM tetap utuh. Nama kosong tidak diisi dari kedekatan semata. 17 pasangan overlap/duplikasi memiliki tautan kandidat; belum ada penghapusan atau keputusan semantik berbasis kandidat saja.
SDN 064992 berstatus Merger/Tidak Aktif di ODS. Fungsi lahan penerus belum diketahui; sampel ditahan alih-alih dibuang atau dianggap di luar kelas.
Institutional document labels do not validate footprint, current licence or surveyed position. Bulk coordinates have no documented accuracy/homology; no position score is calculated.
Keep four categories and existing sample. Education-only research would need a revised question, new sampling frame/allocation and explicit approval; it would not fix missing positional truth.
Jejak: bulk_acquisition_manifest.csv, bulk_spatial_candidates.csv, rth_sample_candidates.csv, attribute_enrichment_history.csv dan pair_evidence_review.csv.

Keputusan individu (identitas, metode, tanggal, dokumen, SHA-256 dan alasan) tercatat dalam references_accepted.csv; lihat juga references_rejected.csv untuk catatan yang ditolak.

## Audit tambahan: sekolah Kota Medan

Cakupan register Kemendikdasmen: 63 halaman; 2985 NPSN unik. Pencocokan satu-ke-satu dengan nama unik atau NPSN tanpa seleksi jarak: 104/276 area dan 47/134 titik. Ini kecocokan identitas, bukan validasi batas poligon atau pengganti sampel asli.
Dari 20 pasangan titik antarsumber, akar rerata kuadrat selisih X/Y/2D = 948.30/4590.15/4687.08 m. Median radial = 237.67 m; P90 empiris = 7816.80 m. Selisih rata-rata X/Y = -178.38/-2039.97 m. Angka ini mengukur perbedaan representasi, bukan bias absolut OSM.
Moran I magnitudo selisih = 0.2989 (p permutasi 0.002); eksploratif, dengan sumber, lokasi dan periode yang tidak seragam.
Atribut negeri/swasta dengan tag operator yang dapat dibandingkan: N=3; OA=1.0; Kappa=1.0. Matriks negeri/swasta: [[2, 0], [0, 1]]. Tidak mewakili poligon tanpa tag sebanding.
CE90 akurasi ditahan: titik fisik homolog, asal posisi, periode pengukuran dan ketelitian referensi tidak dibuktikan. P90 di atas hanya persentil selisih antarsumber.
Bukti: school_identity_census.json, school_agreement_pairs.csv, school_audit.json dan layer GeoPackage sekolah. Desain: docs/DESAIN-SEKOLAH.md.

## Inferensi sesuai desain sampling

Estimasi menggunakan N_h/n_h, berbasis jumlah objek, bukan luas. Setiap sampel terpilih harus memiliki referensi diterima sebelum inferensi populasi. Referensi yang hilang tidak dianggap acak. Label di luar ruang lingkup menjadi kelas tambahan dalam matriks, tidak dibuang.
|Evaluasi|Referensi/sampel|Status|
|---|---|---|
|Klasifikasi|17/100|Belum cukup referensi|
|Posisi|0/50|Belum cukup referensi|

Interval 95% nonlinear: bootstrap berstrata, 999 replikasi seed 42. Strata sensus dipertahankan tetap; strata lainnya diambil ulang dengan penggantian tanpa koreksi populasi terbatas. Interval aproksimasi dapat degenerat pada strata homogen. OA juga menyertakan SE dan interval normal dengan koreksi populasi terbatas. Bukan jaminan cakupan pada sampel kecil.
CE90 = 1,5175 × RMSE 2D adalah estimasi bersyarat; periksa bias, rasio varians dan Shapiro-Wilk. Tidak signifikan tidak membuktikan normalitas. Korelasi spasial melanggar asumsi independensi sederhana.

## Dukungan bukti lokal

Setiap referensi memerlukan berkas bukti di data/references, checksum SHA-256, sumber/tanggal, penelaah, kesesuaian waktu dan independensi. Survei lokal boleh tanpa URL, dengan metode, instrumen, CRS asli, definisi titik homolog dan definisi ketelitian. Pengambilan sumber resmi tidak otomatis merupakan penerimaan ground truth.

## Keputusan kualitas

Kelengkapan nama belum memenuhi contoh ambang 95%. Akurasi posisi, klasifikasi, presisi dan kemutakhiran belum dapat diputuskan tanpa bukti yang mencukupi. Pemeriksaan kode yang lulus tidak berarti data lulus kualitas ilmiah.

