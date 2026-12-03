# Finalisasi GeoMedan SIG 2.0 — Proyek Tahap 2

Run asal: 3051aa05f475.

[PDF final](../outputs/laporan_final.pdf), [QGIS final](../qgis/GeoMedan-Final.qgz), [Metadata final](../outputs/finalisasi/metadata.json), [Bukti pemeriksaan citra](../data/references/imagery_screening.json), [Keputusan semua pasangan](../outputs/finalisasi/keputusan_pasangan.csv), [Klasifikasi berstrata 100](../outputs/finalisasi/klasifikasi_sampel_100.csv).

## Sumber rujukan dan keputusan kelayakan

BIG FU 2011 dan CTSRT SUMUT2 (2013–2019) masing-masing memberi raster berisi data di 3 lokasi uji, tetapi data ketelitian horizontal independen untuk petak itu tidak ditemukan pada metadata yang diperiksa. Esri/Vantor: 22 Juli 2025, piksel 0.34 m, kolom akurasi sumber 8.47 m di tiga lokasi. Nilai ini bukan CE90 hasil studi dan tidak menunjukkan kelayakan referensi untuk ambang studi 2.5 m.

Metadata katalog/raster, koordinat uji, ukuran chip, cap waktu dan SHA-256 dicatat. Tiga lokasi membuktikan akses lokal ke citra, bukan cakupan kota, verifikasi absolut atau independensi pemetaan OSM. Raster tidak didistribusikan. Portal BKAD/Pemko, 63 arsip pendidikan dan dokumen instansi digunakan sesuai jenis bukti.

## Klasifikasi institusi berstrata

Snapshot 921 objek dipertahankan. Klasifikasi tambahan menilai jenis institusi sekolah/TK (bukan tapak) menggunakan 63 halaman resmi Dapodik, 104 poligon terhubung satu-ke-satu. Cakupan terhadap 276 poligon sekolah/TK: 37.68%; sisanya tidak dinilai, bukan dinyatakan salah.

Sampel acak berstrata 100: OA 100.00%, Kappa 1.0000; statistik mentah sampel, bukan estimasi semua sekolah di kota. Sensus kerangka terhubung: OA 98.08%; Kappa 0.8234; Kedua hasil melewati ambang secara deskriptif. Sebanyak 2 ketidaksesuaian berada di empat unit yang tidak terpilih; OA sampel tidak menggantikan hasil 104.

Dua label turunan institusi diisi dari registri: TK Santo Yoseph Medan dan Bharlind School. Tidak mengubah tag OSM atau fungsi kompleks. Ketidaksesuaian label terhadap registri yang sama turun 2 → 0 secara konstruksi; ini bukan validasi pascakoreksi independen.

## Selisih, bias dan pola spasial

RMSE selisih X/Y/2D 742.99 / 1987.26 / 2121.61 m; median 109.49 m; P90 1650.25 m.

Rata-rata ΔX/ΔY -240.47 / -162.85 m (Pemko − BKAD); besar vektor 290.42 m. Median bertanda -10.02 / 42.62 m. Tiga selisih terbesar menyumbang 92.1% jumlah kuadrat; RMSE 2D sensus 61 pasangan 2298.09 m. Tidak ada outlier yang dibuang.

Moran I (999 permutasi, 4-NN simetris): dx 0.0155 (p=0.651); dy -0.0088 (p=0.671); magnitude -0.0608 (p=0.398). Uji eksploratif; ambang Bonferroni α=0,0167. Ini ketidaksepakatan antarsumber, bukan kesalahan salah satu sumber.

Sumber alternatif tidak setara dengan titik fisik homolog: BKAD 1:50.000 serta koordinat Pemko tidak mencatat titik fisik yang diukur. Desain posisi yang layak berikutnya ialah objek stabil dengan titik berdefinisi tunggal (mis. simpang jalan sebidang), sampel acak berstrata kecamatan/tipe, referensi ortho dengan laporan uji independen dan bukti kondisi tetap. Jangan mencocokkan centroid dengan titik GPS yang tidak sepadan.

## Kelengkapan, topologi dan tindakan

3 kelompok NPSN menurunkan jumlah kunci analisis dari 921 ke 916; 921 fitur/geometri asli tetap. Dari 50 kandidat duplikasi, 7 pasangan punya nama unik yang menunjuk NPSN sama dan 43 belum diputuskan. Satu NPSN dapat memiliki beberapa bagian bangunan yang sah. Angka 916 bukan sensus institusi unik.

Overlap >1 m²: 40 sebelum → 40 sesudah. Dari 40, 1 pasangan mempunyai NPSN berbeda (SMA/SMP Santo Thomas); identitas berbeda tidak membuktikan batasnya benar. 39 belum diputuskan. Sliver <1 m²: 0 → 0. Geometri invalid: 0 → 0. Geometri identik: 0. Tidak berlaku: fasilitas diskret bukan layer penutup wilayah; ruang antar fasilitas bukan error gap.

Nama sumber 836/921 → 836/921 (90.77%, belum 95%); kategori 100%. Isian nama yang belum punya bukti tidak direka. Daftar fasilitas nyata tidak cukup lengkap sebagai denominator kelengkapan inventaris.

## PA dan UA — sensus 104

| Kelas | PA | UA |
| --- | --- | --- |
| Sekolah dasar/menengah | 100.00% | 97.98% |
| PAUD | 71.43% | 100.00% |
| Lainnya/tidak sepadan | — | — |

## Matriks sampel 100 — baris referensi, kolom OSM

| Kelas | Sekolah | PAUD | Lainnya |
| --- | --- | --- | --- |
| Sekolah dasar/menengah | 95 | 0 | 0 |
| PAUD | 0 | 5 | 0 |
| Lainnya/tidak sepadan | 0 | 0 | 0 |

## 10 checklist materi 13–14

| Butir | Status | Bukti |
| --- | --- | --- |
| Kriteria dan toleransi | Selesai | Tujuh dimensi; CE90 ≤2,5 m pada 1:5.000, OA ≥85%, Kappa ≥0,80 dan nama/tag wajib ≥95%. |
| Sampling berstrata | Selesai (desain) | Desain awal 50 titik dan 100 poligon. Tambahan: acak 100 dari 104 poligon terhubung (95 sekolah, 5 PAUD; seed 42), serta 50 pasangan SD/SMP untuk posisi relatif. Pemenuhan referensi terpisah. |
| Ground truth | Parsial | Desain awal 17/100 label dan 0/50 titik homolog. Registri memberi label institusi; verifikasi citra belum memberi titik kontrol yang memenuhi syarat. |
| RMSE dan CE90 posisi | Belum selesai (absolut) | RMSE selisih X/Y/2D 742.99 / 1987.26 / 2121.61 m; median 109.49 m; P90 1650.25 m. CE90 absolut tidak dihitung; ambang skala tidak dapat diuji. |
| OA, PA, UA dan Kappa | Selesai (terbatas) | 104 poligon terhubung: OA 98.08%; Kappa 0.8234; tabel PA/UA per kelas tersedia. Bukan akurasi semua fasilitas. |
| Completeness dan topologi | Sebagian | Nama 90.77%, tag 100%. Invalid/sliver 0; 40 overlap. 3 kelompok NPSN menurunkan jumlah kunci analisis dari 921 ke 916; 921 fitur/geometri asli tetap. |
| Bias dan korelasi spasial | Selesai relatif | Plot, pergeseran bertanda dan Moran I per sumbu/magnitudo tersedia untuk 50 pasangan; bias absolut belum diketahui. |
| Visualisasi hasil | Selesai relatif | Matriks, grafik residual, peta selisih dan proyek QGIS terpadu; peta galat absolut belum tersedia. |
| Keterbatasan dan rekomendasi | Selesai | Ketidakpastian sumber, seleksi registri, ketelitian referensi, dan tindakan koreksi dicatat. |
| Laporan dan live demo | Siap lokal | PDF, metadata, README, QGIS, demo lokal, paket ZIP dan build Pages. URL publik hasil ini belum diverifikasi. |

## Rubrik dosen

Desain 20%; metrik 25%; interpretasi/tindakan 25%; visualisasi 15%; dokumentasi dan publikasi 15%. Status di atas bukan prediksi nilai.

[Grafik residual relatif](../outputs/audit_lanjutan/grafik_residual.png)
[Peta selisih relatif](../outputs/audit_lanjutan/peta_selisih.png)
