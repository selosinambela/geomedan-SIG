# Catatan validasi implementasi

Diperbarui pada 3 Desember 2026. Ini pengujian perangkat lunak dan integritas data, **bukan pengesahan akurasi terhadap ground truth**.

| Pemeriksaan | Bukti / hasil |
|---|---|
| Rumus klasifikasi | Fixture materi 3×3 menghasilkan OA 130/150, Kappa 0,8; PA/UA diuji terpisah. |
| RMSE/CE90 | Fixture residual (3,4), (-3,-4) menghasilkan RMSE 5 m, CE90 7,5875 m, bias 0; dataset kosong menghasilkan null. |
| Sampling | Deterministik, tanpa ID berulang, menangani strata kecil; dataset aktual menghasilkan 50 titik + 100 poligon. |
| Multipolygon | Uji lubang dengan pulau bagian dalam mempertahankan luas/validitas; way terbuka tidak dijadikan poligon. |
| Referensi | Duplikasi, OSM sebagai referensi, tanggal invalid, titik tidak homolog dan ketelitian yang tidak cukup ditolak. |
| Data aktual | 921 ID unik dan tag asli cocok raw; geometri valid dan di dalam batas; titik sama dengan koordinat sumber. |
| QGIS | Proyek dibaca ulang, semua layer valid EPSG:32647, jumlah objek konsisten; layer overlap berisi 40 pasangan kandidat. |
| Konsistensi | GeoJSON, bundle situs, hasil Python/JavaScript, CSV, metrik, jumlah layer QGIS dan SHA-256 diperiksa. |
| Browser | Edge/Chromium headless: 1440×1000, 768×1000, 390×1000, 320×640, 390×420, 1440×450. Enam rute pada setiap ukuran, tanpa overflow horizontal. |
| Interaksi | Tombol hero melewati sticky header, navigasi kembali, Escape menu mobile, layer BIG/overlap, filter 50/100 sampel, pencarian ID, popup sumber, filter kosong dan reset diperiksa. |
| Inferensi | Pembobotan N_h/n_h dibuktikan dengan fixture OA 95% dibanding OA sampel 75%; nonrespons menahan inferensi populasi; kelas di luar ruang lingkup tetap menjadi error. |
| Bukti lokal | Checksum salah, path keluar folder, dan sumber OSM ditolak. Bukti survei lokal tidak memerlukan URL. |
| Populasi beku | ID dan SHA-256 geometri setiap objek dibandingkan dengan paket penelitian awal; tetap 921 objek. |
| Unduhan | Semua 12 tautan unduhan mengembalikan HTTP 200. |
| PDF | Laporan dan layout QGIS dirender ulang menjadi gambar dan diperiksa; font tertanam menghasilkan teks yang terbaca. |
| Console | Tidak ditemukan page error atau console error pada alur yang diuji tanpa basemap eksternal. |
| GitHub Pages | Build statis diuji pada subfolder `/dist/index.html`: 36 pemeriksaan rute dan 12 unduhan lulus; run ID browser cocok dengan hasil pipeline. Publikasi daring belum dilakukan. |

Pengujian browser memakai [test_browser.mjs](../tools/test_browser.mjs), pengujian pipeline memakai [test_pipeline.py](../tests/test_pipeline.py), dan pemeriksaan data memakai [verify_data.py](../tools/verify_data.py). Fixture unit test dipisahkan dari data penelitian. Hasil runtime dan screenshot QA lokal berada di folder `.qa/`, tidak diterbitkan sebagai data penelitian.

[validation-results.json](./validation-results.json) menyimpan hasil siklus perangkat lunak sebelumnya. Setelah akuisisi massal, bukti terbaru dicatat terpisah dalam [research-run-validation.json](./research-run-validation.json): pembacaan ulang QGIS, konsistensi keluaran, dan pengujian khusus halaman Evaluasi. Status PASS tidak menggantikan validasi ilmiah.

[presentation-validation.json](./presentation-validation.json) mencatat pemeriksaan penyajian terbaru: build subfolder, 36 pemeriksaan rute, 12 unduhan, grafik dan peta audit pada tiga ukuran layar, serta pencocokan checksum keluaran penelitian. Run ID, dataset, laporan, metadata dan proyek QGIS tidak berubah.

[Validasi final](./finalisasi-validation.json) mencatat hasil build dan browser terbaru: 36 pemeriksaan rute, 12 unduhan HTTP, 3 ukuran layar Evaluasi, dan 21 layer QGIS. Ini pengujian lokal, bukan bukti penerbitan daring atau kelayakan CE90.

## Mengulang

1. `npm install` untuk dependensi pengujian browser, lalu `npm start`.
2. Terminal lain: `npm test` dan `node tools/test_browser.mjs`.
3. Windows memakai Edge terpasang; jika lokasinya berbeda, set `BROWSER_PATH`. Sistem lain dapat memasang browser Playwright dengan `npx playwright install chromium`.
4. `powershell -ExecutionPolicy Bypass -File scripts/run-pipeline.ps1 -Offline` menjalankan pipeline dan pengujian GIS.
5. Setelah pipeline, ulangi browser terhadap hasil terbaru, lalu jalankan `node tools/record_validation.mjs` untuk menggabungkan hasil aktual. Perintah ini menolak status selain PASS dan run ID browser yang tidak cocok. Jalankan `npm run build` kembali agar catatan validasi terbaru masuk paket situs.

Basemap jaringan opsional tidak dipakai sebagai referensi pengujian posisi. Batas BIG sudah dibandingkan; 17 label tematik diterima. Penelaahan 83 poligon lain, 50 posisi, presisi, ketelitian sumber, definisi fasilitas unik, keputusan overlap dan publikasi daring masih memerlukan tindak lanjut.
