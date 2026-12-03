# Audit lanjutan GeoMedan SIG 2.0

Revisi terkini: [finalisasi Tahap 2](FINALISASI.md) memuat pemeriksaan citra, sampel acak 100 poligon, status koreksi, dan QGIS terpadu. Angka di bawah tetap merupakan hasil audit tambahan asli.

## Ruang lingkup dan status

Snapshot penelitian asli tetap 921 objek; pengujian asli tetap 17/100 label dan 0/50 titik homolog. Audit tambahan memakai data yang sudah diarsipkan dari OSM, registri Kemendikdasmen, Geoportal Medan (BKAD), dan Medan Terkini. Tidak ada koordinat, geometri, maupun label yang dibuat untuk menggantikan ground truth. Audit ini menambah hasil nyata, bukan klaim bahwa seluruh checklist telah selesai. Persetujuan dosen diperlukan jika pembandingan antarsumber akan digunakan sebagai pengganti uji akurasi absolut.

## Metode dan hasil

- **Klasifikasi poligon:** seluruh 104 poligon sekolah/TK yang terhubung satu-ke-satu dengan 104 NPSN unik dari 2.985 institusi, di dalam strata 99 tag school dan 5 tag kindergarten. Kelas referensi ditentukan dari kolom bentuk pendidikan registri, sementara prediksi dari tag OSM asli. Kunci identitas nama/NPSN tidak menggunakan jarak atau nilai hasil uji. Karena 104 sudah memenuhi jumlah minimum, semua unit yang terhubung dianalisis; tidak dipilih hanya yang benar. Hasil: 102 sesuai, 2 berbeda, OA 98,08%, Kappa 0,8234. PA sekolah 100%, UA sekolah 97,98%; PA PAUD 71,43%, UA PAUD 100%. Dua perbedaan merupakan tag school pada objek TK Santo Yoseph Medan dan Bharlind School, yang tercatat sebagai TK pada registri. Usulkan penelaahan peruntukan kompleks dan koreksi tag bila dipastikan. Kerangka terhubung tidak mewakili 276 poligon sekolah/TK OSM yang lebih luas atau seluruh fasilitas publik. Nama dapat memuat jenjang; klasifikasi bersyarat ini tidak menguji ketepatan footprint maupun kondisi lapangan.
- **Konsistensi posisi:** terdapat 61 NPSN dengan pasangan koordinat unik dari dua produk pemerintah. 50 dipilih acak berstrata menurut bentuk pendidikan (28 SD dan 22 SMP; seed 42; 39 SD dan 22 SMP dalam kerangka). Tidak memilih berdasarkan besar selisih; pasangan ekstrem tidak dibuang. Pembandingan dilakukan dalam EPSG:32647, arah selisih tabel Pemko dikurangi BKAD. RMSE selisih X 742,99 m; Y 1.987,26 m; 2D 2.121,61 m; median 109,49 m, P90 empiris 1.650,25 m. Moran I magnitudo selisih -0,0608, p permutasi 0,398; tidak ada bukti kuat pola pengelompokan spasial pada sampel ini. Perbedaan besar perlu diperiksa terhadap lokasi fisik dan periode pengamatan. RMSE selisih bukan RMSE akurasi; P90 bukan CE90 akurasi absolut. Data BKAD seri 1:50.000 dan koordinat tabular tidak mendokumentasikan ketelitian titik fisik homolog. Produksi koordinat kedua produk juga belum terbukti independen. Jangan menyatakan salah satu sumber salah atau lulus toleransi.
- **Titik terhadap area:** 67 poligon OSM yang terhubung memiliki koordinat instansi yang dapat dibandingkan berdasarkan prioritas sumber tetap. 40 titik tercakup area/batas, 27 berada di luar. Ini ukuran konsistensi lokasi institusi terhadap area, bukan galat titik homolog.

## Sumber dan reproducibility

- [Definisi OSM amenity=school](https://wiki.openstreetmap.org/wiki/Tag:amenity%3Dschool) dan [amenity=kindergarten](https://wiki.openstreetmap.org/wiki/Tag:amenity%3Dkindergarten).
- [Registri satuan pendidikan Kemendikdasmen](https://referensi.data.kemendikdasmen.go.id/pendidikan/dikdas/076000/2) dan 63 arsip daftar kecamatan/jenjang, dengan URL dan checksum pada CSV.
- [WFS Geoportal Medan PENDIDIKAN_PT_50K](https://geoportal.medan.go.id/geoserver/palapa/ows?service=WFS&version=2.0.0&request=GetFeature&typeName=palapa:PENDIDIKAN_PT_50K&outputFormat=shape-zip). Koordinat dibaca dari shapefile asli; sumbu diperiksa terhadap CRS dan rentang Kota Medan. Tidak memakai GeoJSON WFS yang terbulatkan.
- [Medan Terkini](https://medanterkini.medan.go.id/dokumentasi-api). Baris dan sel koordinat diverifikasi kembali dari XLSX asli serta checksum manifest. Jika kolom lintang/bujur terbalik, dibetulkan urutan sumbu secara terdokumentasi, tanpa membuat angka baru. Konflik koordinat dalam satu sumber ditahan. Tanggal akses/publikasi bukan tanggal survei.

Setiap pasangan tersedia dalam `outputs/audit_lanjutan/` dengan ID, URL, file sumber, checksum dan koordinat/kelas. Hasil lengkap 61 pasangan juga disimpan, tidak hanya 50 sampel.

Untuk mengulang audit tambahan (opsional, tidak perlu untuk demo):

```powershell
python -m pip install geopandas fiona shapely pyproj scipy matplotlib reportlab pypdf
python -m scripts.audit_lanjutan
npm run build
```

Jalankan dari direktori utama dengan Python biasa, setelah pipeline asli jika diperlukan. Audit tambahan menggunakan arsip lokal, tanpa koneksi internet. QGIS asli tetap tersedia dan tidak diubah. Tambahkan `qgis/audit-lanjutan.gpkg` ke QGIS; enam layer sudah diperiksa jumlah fitur dan CRS menggunakan Fiona/GDAL, tetapi PyQGIS tidak tersedia pada lingkungan revisi ini. Tidak mengklaim uji pembukaan QGIS GUI baru. Laporan gabungan: `outputs/laporan_lengkap.pdf` (laporan asli ditambah lampiran audit).

## Kesesuaian dengan materi 13–14

| Butir | Status |
|---|---|
| Kriteria/toleransi | Terdokumentasi; ambang studi awal tetap, tidak diterapkan sebagai sertifikasi posisi relatif. |
| 50 titik dan 100 poligon berstrata | Desain awal tersedia; audit tambahan 50 pasangan koordinat dan 104 area yang terhubung. |
| Ground truth | Belum lengkap untuk desain awal; registri untuk label institusi, bukan ketelitian posisi. |
| RMSE/CE90 | RMSE selisih X/Y/2D terukur; CE90 absolut belum tersedia. |
| OA/PA/UA/Kappa | Tersedia pada audit klasifikasi sekolah yang terhubung; inferensi populasi awal belum tersedia. |
| Kelengkapan/topologi | Audit struktural asli tersedia; keputusan semantik overlap/duplikasi belum selesai. |
| Bias/pola error | Pola selisih relatif dan Moran I terukur; bias absolut belum diketahui. |
| Visualisasi | Grafik, matriks, peta dan CSV tambahan tersedia. |
| Keterbatasan/rekomendasi | Terdokumentasi. |
| Laporan/metadata/publikasi | Laporan gabungan dan paket statis tersedia; GitHub Pages belum dipublikasikan. |

## Verifikasi revisi

Lihat `docs/audit-lanjutan-validation.json` dan `docs/audit-lanjutan-browser.json`. Pengujian DOM offline pada enam halaman dan tiga ukuran layar lulus; akses URL melalui browser diblokir lingkungan revisi, sehingga bukan uji navigasi server maupun publikasi GitHub Pages. Pengujian JavaScript dan build statis juga lulus. Seluruh 51 checksum hasil awal tetap utuh.
