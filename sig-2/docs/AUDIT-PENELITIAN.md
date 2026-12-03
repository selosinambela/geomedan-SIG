# Audit penelitian GeoMedan SIG 2.0 — 3 Desember 2026

Snapshot 921 objek dan desain sampel 50 titik/100 poligon dipertahankan. [Daftar keputusan](../outputs/references_accepted.csv) berisi 17 label institusi yang diterima: 8 pendidikan, 6 kesehatan, 1 transportasi, 2 ruang terbuka. Label mencerminkan identitas dan fungsi berdasarkan dokumen, tanpa pengesahan batas poligon atau ketelitian posisi. Lihat [hasil terukur](../outputs/summary.json), [laporan](../outputs/laporan.md) dan [manifest akuisisi](../outputs/bulk_acquisition_manifest.csv).

| Sumber massal | Hasil pemeriksaan | Peran dalam penelitian |
|---|---|---|
| [API Satu Data Kota Medan](https://medanterkini.medan.go.id/dokumentasi-api) | Katalog 1.239 dataset, 2.986 sumber berkas. 1.402 baris nama dari 38 berkas sekolah/rumah sakit; 799 pasangan angka lulus cek rentang kasar dan 13 baris bermasalah kolom/rentang. Baris lintas berkas dapat berulang. | Kandidat identitas. Daftar Dinkes 2026 menguatkan label 6 rumah sakit; tabel lama hanya untuk identitas dengan pembaruan status resmi lainnya. |
| [Geoportal Kota Medan](https://geoportal.medan.go.id/main/katalog) | BKAD: 260 titik pendidikan (seri 1:50.000); Bappeda: 1.074 area RTH. Arsip WFS asli disimpan; urutan sumbu ditangani tanpa pembulatan. GeoJSON WFS membawa angka dengan presisi tampilan 4 desimal dan tidak dipakai untuk overlay. | Kandidat lokasi sekolah dan pembanding RTH. Ada 13 sampel ruang terbuka beririsan dengan RTH; penetapan RTH tidak otomatis membuktikan penggunaan aktual. Tanggal publikasi 2025 bukan tanggal survei. |
| [Katalog citra BIG](https://geoservices.big.go.id/raster/rest/services/IMAGERY?f=pjson) | Foto udara Kota Medan 2011; mosaik Sumatera 2013–2018 dan Sumut 2013–2019. | Di luar jendela waktu studi. Ukuran piksel bukan ketelitian horisontal yang teruji; belum ada seri citra layak untuk 50 titik homolog. |

Kasus SD 064992 berstatus *merger/tidak aktif* di registri ODS. Status lama tidak diganti otomatis: lokasi dapat tetap berfungsi sebagai sekolah penerus. Penelaahan pasangan dilakukan pada 40 overlap dan 50 pasangan kandidat duplikasi; [tabel bukti tiap pasangan](../outputs/pair_evidence_review.csv) memisahkan kesamaan identitas dari keputusan penghapusan. [Riwayat atribut](../outputs/attribute_enrichment_history.csv) menyimpan nama/alamat instansi di bidang terpisah, termasuk sumber dan hash. Kelengkapan nama OSM tetap 90,77%; kandidat kedekatan saja tidak dipakai mengisi 85 nama kosong.

| Checklist Materi 13–14 | Status berdasarkan bukti |
|---|---|
| 1. Kriteria dan toleransi | Terdokumentasi; ambang operasional studi, bukan hasil lulus. |
| 2. Sampling | Selesai pemilihan 50 titik dan 100 area; 50 titik masih kandidat homologi. |
| 3. Ground truth | 17/100 label dokumen, 0/50 titik posisi; identitas, tanggal dan metode tercatat per keputusan. |
| 4. RMSE/CE90 | Belum terukur tanpa titik referensi homolog. |
| 5. OA/PA/UA/Kappa | Terhitung pada subset telaah; tidak representatif untuk populasi. |
| 6. Completeness/topologi | Nama di bawah ambang 95%; geometri bersih invalid 0, 40 overlap/50 kandidat duplikasi belum disahkan secara semantik. |
| 7. Bias dan korelasi | Belum terukur tanpa residual posisi; ketidakpastian populasi ditahan. |
| 8. Tabel, grafik, peta | Grafik cakupan dan layer pembanding tersedia; peta residual menunggu pasangan posisi. |
| 9. Keterbatasan/rekomendasi | Tercatat di laporan dan audit, termasuk bias ketersediaan referensi dan kasus merger. |
| 10. Pelaporan/publikasi | PDF, metadata, proyek QGIS dan demo lokal tersedia; publikasi daring belum dilakukan. |

Rubrik dosen membobot desain 20%, metrik 25%, interpretasi/tindakan 25%, visualisasi 15%, dan dokumentasi/publikasi 15%. Desain didokumentasikan; metrik dan visualisasi masih parsial karena tidak ada residual posisi. Interpretasi saat ini hanya berlaku pada kelengkapan/struktur dan subset. Tidak diberikan nilai kelulusan penelitian.

Alternatif sekolah telah dijalankan sesuai [desain audit tambahan](./DESAIN-SEKOLAH.md). Daftar kementerian mencakup 2.985 NPSN; 104 poligon dan 47 titik OSM cocok secara identitas. Dari 20 pasangan koordinat, ada selisih hingga beberapa kilometer; perbedaan ini tidak dapat diatribusi pada salah satu sumber. Bukti status operator sebanding tersedia hanya untuk tiga poligon. RTH dan rumah sakit juga belum memberi titik fisik homolog. Karena itu audit sekolah melengkapi studi awal tanpa menggantikan sampel atau menyatakan validasi posisi selesai.

Untuk reproduksi, jalankan dari root proyek dengan Python biasa (`xlrd` diperlukan untuk satu XLS lama): `python -m pipeline.bulk_sources`, `python -m scripts.acquire_bulk_candidates`, `python -m scripts.inspect_bulk_tables`, lalu `python -m scripts.match_bulk_references`. Skrip WFS/overlay `scripts.inspect_bulk_gis` dijalankan melalui Python QGIS. `scripts.acquire_school_updates` mengikuti NPSN yang ditemukan pada pencocokan massal; `scripts.record_bulk_review` merekam keputusan yang sudah diperiksa dan tidak menimpa keputusan yang ada. Jalankan pipeline analisis dalam mode `-Offline` untuk mengekspor ulang dari arsip bukti tersimpan.

Revisi tambahan: lihat [Audit lanjutan](./AUDIT-LANJUTAN.md) dan [laporan lengkap](../outputs/laporan_lengkap.pdf). Hasil dan keterbatasan desain awal di atas tidak diubah.
