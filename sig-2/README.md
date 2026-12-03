# GeoMedan SIG 2.0

**[Buka GeoMedan SIG 2.0](https://selosinambela.github.io/geomedan-SIG/sig-2/) | [Buka versi sebelumnya](https://selosinambela.github.io/geomedan-SIG/)**
## Evaluasi Akurasi dan Kualitas Data Spasial Fasilitas Publik Kota Medan

Vaidon Shello Sinambela · NIM 241712052

Lanjutan [GeoMedan SIG](https://github.com/selosinambela/geomedan-SIG), snapshot asal `a8c7dff940100e853501a3133a7380e81ea71d3d`. Rumus Medan LandCheck diadaptasi untuk empat kategori. Materi 13–14, Dr. Syahriol Sitorus, M.IT.

**Dataset penelitian telah diakuisisi ulang. Ground truth belum mencukupi; tidak ada klaim lulus akurasi.** Dataset lama 31 objek dan simulasi tidak masuk situs/pipeline penelitian.

## Buka hasil

- Klik dua kali [index.html](./index.html): dataset lokal langsung tampil tanpa input pengguna. Peta dasar OSM opsional membutuhkan internet.
- Atau jalankan `npm start`, buka http://127.0.0.1:8000.
- Buka [proyek QGIS final](./qgis/GeoMedan-Final.qgz) dari folder hasil ekstrak ZIP; layer asli, audit sekolah, dan koreksi analitis sudah tertaut.
- Baca [PDF final](./outputs/laporan_final.pdf), [10 checklist dan rubrik](./docs/FINALISASI.md), [metadata final](./outputs/finalisasi/metadata.json), dan [hasil desain awal](./outputs/summary.json).
- Untuk presentasi, ikuti [panduan demo lima menit](./docs/DEMO.md).

## Finalisasi materi 13–14

Dari kerangka 104 poligon sekolah/TK terhubung, ditarik sampel acak 100 poligon (strata 95 sekolah dan 5 PAUD); seluruh 104 tetap dilaporkan sebagai sensus kerangka. Dua label institusi dianotasi dari registri. Untuk hitungan analitis sekolah, tiga kelompok NPSN menyatukan 8 fitur menjadi 3 kunci; 921 fitur OSM tetap utuh. Raster BIG berhasil diperoleh untuk tiga lokasi, tetapi bukti ketelitian dan titik fisik homolog untuk CE90 belum tersedia. Hasil dan keputusan lengkap ada di [finalisasi](./docs/FINALISASI.md).

Untuk membangun ulang lampiran final dari artefak yang sudah ada, jalankan launcher Python QGIS (offscreen) dengan `-m scripts.finalize_study`, lalu `npm test` dan `npm run build`. Penyegaran bukti citra terpisah melalui `-m scripts.probe_reference_imagery`; tidak diperlukan untuk demo atau build Pages.

## Snapshot penelitian

Akuisisi 2 Desember 2026. 1.023 objek hasil query; 101 di luar batas dan 1 outer member yang sudah terwakili relasi dikeluarkan. **921 objek bersih**: pendidikan 507, kesehatan 288, transportasi 61, ruang terbuka 65. Terdapat 353 titik dan 568 area, termasuk dua MultiPolygon. Semua berasal dari node/way/relation OSM; tidak membuat buffer atau koordinat referensi sintetis.

Batas administratif OSM [relation/8484616](https://www.openstreetmap.org/relation/8484616), kode 12.71, bukan bbox. Geometri batas valid dan telah dibandingkan dengan layanan resmi BIG; perbandingan ini bukan pengesahan hukum batas. Dataset merupakan objek terpetakan, bukan inventaris seluruh institusi atau jaminan akses publik.

Sampling 50 titik dan 100 poligon berhasil dengan seed 42. Kelengkapan atribut nama+tag kategori **95,39%** (85 nama kosong). Geometri bersih invalid 0; kandidat overlap >1 m² 40; sliver <1 m² 0; gap tidak berlaku pada fasilitas diskret. Angka rinci selalu mengikuti [summary.json](./outputs/summary.json).

**Referensi diterima: 17 label tematik dari 100, 0 posisi dari 50.** Katalog Satu Data dan Geoportal Kota Medan menyediakan 1.402 baris calon identitas serta layer 260 titik sekolah dan 1.074 poligon/multipoligon RTH. Data ini menyaring kandidat; label tertentu diperiksa dengan dokumen resmi, dan tidak ada koordinat portal yang dianggap titik homolog. OA, PA, UA dan Kappa adalah statistik subset yang berhasil ditelaah. RMSE/CE90, bias, Moran I dan estimasi populasi belum tersedia. Lihat [audit penelitian dan reproduksi akuisisi](./docs/AUDIT-PENELITIAN.md).

Finalisasi 3 Desember 2026: nama terisi **90,77%** (belum memenuhi ambang 95% per atribut); 40 overlap terdiri dari 33 kontainmen dan 7 overlap sebagian; ditemukan 50 pasangan kandidat duplikasi entitas, belum diputuskan sebagai duplikat. Batas resmi BIG edisi Juni 2026 berhasil dibandingkan: IoU 99,6704%, selisih simetris 0,920 km², 0 objek sepenuhnya di luar dan 3 memotong batas BIG. Dataset tetap 921 objek; identitas dan geometri dikunci oleh [snapshot populasi](./data/raw/study_population.json).

[Audit tambahan sekolah](./docs/DESAIN-SEKOLAH.md) memakai 63 daftar resmi per kecamatan/jenjang. Audit terdahulu mencatat 104 poligon yang cocok secara identitas dan 20 pasangan OSM–Pemko; ini berbeda dari 50 pasangan BKAD–Pemko pada audit lanjutan. Selisih antarsumber tidak dilaporkan sebagai akurasi absolut. Statistik, gambar, pasangan dan layer QGIS dibuat dari hasil yang sama.

## Satu pipeline Windows

Prasyarat: QGIS LTR dengan Python, Shapely, pyproj, NumPy, SciPy, Matplotlib dan ReportLab (sudah diuji pada QGIS 3.44.13). Node.js 22+ untuk pengemasan website; website sendiri tanpa npm dependencies.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1
# Reproduksi snapshot tanpa jaringan:
powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1 -Offline
# Snapshot studi dibekukan: -Refresh ditolak sebelum data mentah ditimpa.
# Akuisisi baru harus dilakukan sebagai versi penelitian terpisah.
# Lokasi QGIS khusus:
powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1 -QgisRoot "C:/Program Files/QGIS 3.44.13"
```

Pipeline: akuisisi/cache → perakitan multipolygon → validasi/cleaning → EPSG:32647 → clipping → sampling → evaluasi → GeoJSON/CSV/GPKG/QGZ/PDF/grafik → pengujian → paket situs. Mode online juga mencari kandidat referensi kementerian dan batas BIG; mode offline menggunakan bukti tersimpan. Permintaan gagal tidak berubah menjadi data dummy. Hash populasi melindungi 921 geometri penelitian. Tutup proyek QGIS sebelum menulis ulang GeoPackage.

[Daftar keputusan referensi](./outputs/references_accepted.csv) tersedia di situs. Berkas observasi asli dan bukti yang diperlukan untuk reproduksi tersimpan dalam paket penyerahan lokal.

## Struktur

- [pipeline/](./pipeline/): konfigurasi, akuisisi, geometri, metrik, evaluasi, ekspor QGIS, pelaporan.
- [data/raw/](./data/raw/): respons Overpass asli dan manifest query/hash.
- [data/clean/](./data/clean/): geometri bersih dan sampel EPSG:4326.
- [data/references/](./data/references/): observasi dan registri kandidat independen, terpisah dari OSM.
- [outputs/](./outputs/): sumber angka tunggal, laporan, CSV, grafik, log eksklusi/proses dan checksum.
- [qgis/](./qgis/): GeoPackage EPSG:32647 dan proyek/layout QGIS dengan path relatif.
- [assets/](./assets/): UI modular, Leaflet lokal, mesin LandCheck, bundle hasil pipeline.
- [tests/](./tests/), [tools/](./tools/): pengujian rumus dan integritas data.
- [scripts/](./scripts/): launcher Windows, preview, build, paket serah-terima.

Arsip LandCheck dan clone proyek awal disimpan lokal di folder yang diabaikan Git, serta tidak dimasukkan ke paket publik. Dataset landuse lama juga tidak dipakai.

## Pengujian

`npm test` memeriksa rumus JavaScript, null handling, keamanan teks sumber, filter data aktual, binding DOM, navigasi dan konsistensi bundle. Launcher pipeline menjalankan unit test Python, pemeriksaan koordinat terhadap sumber, clipping, sampel unik, pembacaan ulang QGIS, CRS/count dan validitas geometri, serta checksum. Ringkasan pemeriksaan browser tersedia di [VALIDASI.md](./docs/VALIDASI.md).

Fixture pengujian adalah contoh analitis khusus unit test, tidak masuk dataset penelitian atau website.

## GitHub Pages

1. Jalankan `npm run build`. Buka `dist/index.html`, atau jalankan `npm start` lalu buka `http://127.0.0.1:8000/dist/index.html#evaluasi` untuk meninjau tautan relatif.
2. Pada repository, pilih **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Masukkan paket sumber ke branch `main`, atau jalankan **Actions → Publish GeoMedan → Run workflow**. Workflow Pages di paket sumber memeriksa dan mengunggah `dist/`, tanpa mengunduh data baru atau menjalankan QGIS.

Publikasi daring belum dilakukan dalam pekerjaan lokal ini. Dokumen instansi PDF disimpan lokal untuk penelaahan; build situs menautkan URL resmi dan tidak mengunggah PDF instansi yang lisensi redistribusinya belum dikonfirmasi.

## Atribusi

Data fasilitas/batas © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). Leaflet 1.9.4 BSD-2-Clause; lisensi disertakan. Referensi pemerintah mengikuti ketentuan sumber masing-masing. Materi dosen digunakan sebagai acuan metode dan checklist, tidak disalin menjadi dataset penelitian.

## Audit tambahan (revisi akhir)

Tersedia pengujian 104 poligon sekolah terhadap jenis pendidikan pada registri resmi, 50 pasangan koordinat produk pemerintah, dan 67 perbandingan titik terhadap area OSM. Hasil disajikan pada bagian Evaluasi tanpa mengubah data/desain asli. Lihat [metodologi, hasil, dan batas kesimpulan](docs/AUDIT-LANJUTAN.md), [laporan PDF gabungan](outputs/laporan_lengkap.pdf), serta [panduan demo](docs/DEMO.md). Layer audit sudah tertaut di proyek QGIS final. Uji posisi absolut masih belum lengkap; pembandingan antarsumber tidak menggantikan ground truth.
