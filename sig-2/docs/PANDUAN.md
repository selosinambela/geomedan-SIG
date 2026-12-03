# Panduan singkat GeoMedan SIG 2.0

## Melihat hasil
Buka [website](../index.html). Enam halaman: Beranda, Jelajah Peta, Data & Metodologi, Evaluasi, Kesimpulan, Dokumentasi. Hasil aktual langsung tersedia. Di peta, cari nama/ID/alamat; filter kategori, geometri dan sampel; pilih daftar atau objek untuk popup sumber. Peta dasar OSM membutuhkan internet, sedangkan geometri dan analisis tetap lokal.

## QGIS
1. Buka [GeoMedan-SIG-2.qgz](../qgis/GeoMedan-SIG-2.qgz). Simpan [geomedan.gpkg](../qgis/geomedan.gpkg) dalam folder yang sama.
2. CRS analisis EPSG:32647. Layer titik, area, batas, sampel, serta kandidat overlap tersedia.
3. Layer sampel, kandidat overlap, batas pembanding BIG dan selisih batas dinonaktifkan secara default; aktifkan pada panel Layers. Website juga memiliki pilihan Kandidat overlap dan Batas BIG.
4. Layout “Sebaran fasilitas dan status validasi” tersedia melalui Project → Layouts.
5. Kandidat overlap bukan otomatis error; cek kompleks pendidikan/kesehatan yang bertumpuk. Gap tidak berlaku pada objek fasilitas diskret.
6. Tutup proyek sebelum regenerasi pipeline supaya GeoPackage tidak terkunci.

## Mengulang pipeline
Jalankan dari root proyek:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1 -Offline
```

Tanpa `-Offline`, cache dipakai bila query/hash cocok; sumber yang belum tersedia diunduh dan kandidat referensi dicari. Snapshot 921 objek dibekukan; `-Refresh` ditolak sebelum mengubah data mentah. Buat versi studi terpisah untuk akuisisi baru. Gunakan `-QgisRoot` bila QGIS di lokasi lain. Kegagalan akuisisi tidak diganti data simulasi. Log eksklusi menjelaskan objek yang tidak dipakai.

## Pengumpulan referensi
1. Bekukan [samples.csv](../outputs/samples.csv), raw snapshot, seed, dan checksum.
2. Gunakan [reference_template.csv](../outputs/reference_template.csv) untuk menambahkan baris ke `observations.csv` dalam paket penyerahan lokal; pertahankan referensi yang sudah diterima. Regenerasi pipeline tidak menimpa observasi.
3. `kind` adalah `position` atau `classification`; `id` harus sama dengan sampel.
4. Isi `source_url`, `source_date` (YYYY-MM-DD), `notes` (bukti pencocokan), dan `reviewer`.
5. Isi `independent=yes`, `temporal_match=yes`, `decision=accepted` hanya sesudah bukti diperiksa. Dua sumber OSM tidak independen.
6. Klasifikasi: `reference_class` salah satu Pendidikan, Kesehatan, Transportasi, Ruang Terbuka, atau **Di luar ruang lingkup**. Kelas terakhir tetap masuk matriks sebagai kesalahan terhadap label fasilitas. Jangan menyalin label OSM. Tetapkan label berdasarkan bukti independen yang sesuai objek dan tahun.
7. Posisi: isi `reference_lon`, `reference_lat` WGS84 desimal, `accuracy_m` positif dan lebih baik dari 2,5 m, serta `homologous=yes`. Pastikan titik fisik yang sama; koordinat gerbang, pusat fasilitas dan sudut bangunan tidak saling menggantikan. Simpan metode/CRS asli dalam bukti.
8. Simpan bukti di dalam folder data/references. Isi `evidence_file` dengan path relatif terhadap folder tersebut, `evidence_sha256`, `evidence_kind` (official_document, verified_imagery, field_survey), dan `source_date_role`. Posisi juga memerlukan `source_crs`, `point_definition`, `accuracy_definition`. Survei lokal boleh tanpa URL, tetapi wajib `survey_method` dan `instrument_id`. Hitung checksum dengan `Get-FileHash -Algorithm SHA256`. Tidak boleh memakai path di luar folder referensi.
9. Jalankan pipeline, periksa [references_accepted.csv](../outputs/references_accepted.csv) dan [references_rejected.csv](../outputs/references_rejected.csv).
10. Baris duplikat, tanggal invalid, kelas tidak dikenal, sumber OSM langsung atau bukti wajib kosong ditolak. Gerbang otomatis tidak menggantikan pemeriksaan metodologis oleh penelaah.
11. Bila target referensi belum tercapai, laporkan hasil parsial. Jangan menghapus outlier tanpa bukti dan catatan.

## Rumus dan keputusan
Baris confusion matrix adalah referensi; kolom OSM. PA memakai total baris, UA memakai total kolom. OA tak berbobot adalah OA sampel. RMSE memakai selisih meter UTM; CE90 estimasi membutuhkan normal sirkular tanpa bias. Grafik residual, P90 empiris, CI mean dan Moran I mendukung diagnosis; periksa asumsi sebelum menyimpulkan.

Completeness mengukur nama dan tag kategori pada objek terpilih, bukan jumlah fasilitas dibanding seluruh populasi. Null berarti belum diuji, bukan nol. Skor audit tujuh dimensi tidak diterbitkan bila bukti belum lengkap.

## Paket pengumpulan
Laporan PDF/MD, GeoPackage/QGZ, GeoJSON, CSV sampel dan hasil, grafik, metadata dan log proses sudah disediakan. Lampirkan bukti ground truth yang sah ketika tersedia. `npm run build` menghasilkan paket GitHub Pages. Situs publik tidak meminta input/unduhan pengunjung untuk melihat penelitian.

Lihat [referensi independen](./REFERENSI.md), [laporan](../outputs/laporan.md), dan [catatan validasi](./VALIDASI.md).
