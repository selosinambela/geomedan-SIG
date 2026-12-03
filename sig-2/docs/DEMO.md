# Demo GeoMedan SIG 2.0 — 5 menit

Buka [website lokal](../index.html) langsung, atau jalankan `npm start` dan buka http://127.0.0.1:8000. Siapkan [PDF final](../outputs/laporan_final.pdf). Di QGIS buka [GeoMedan-Final.qgz](../qgis/GeoMedan-Final.qgz) dari folder hasil ekstrak ZIP; semua layer sudah ditautkan dengan path relatif.

1. **Beranda dan Peta (menit 0–1):** 921 fitur OSM (353 titik, 568 area). Pilih Pendidikan, klik objek dan tunjukkan tag asli, ID dan sumber.
2. **Evaluasi klasifikasi (menit 1–2):** jelaskan 100 poligon berstrata dari 104 yang terhubung ke registri. Pada seluruh 104: 102 sepakat, OA 98,08%, Kappa 0,8234. Tunjukkan PA PAUD 71,43% dan dua anotasi kelas yang dikoreksi secara terpisah dari OSM.
3. **Evaluasi posisi (menit 2–3):** tunjukkan peta dan grafik 50 pasangan BKAD–Pemko (median 109,49 m; RMSE selisih 2D 2.121,61 m). Ini bukan uji galat posisi OSM. BIG memberi raster di tiga lokasi; metadata Esri mencatat piksel 0,34 m dan akurasi sumber 8,47 m. Belum ada titik homolog untuk menguji CE90 2,5 m; jangan sebut P90 selisih sebagai CE90.
4. **Kualitas dan QGIS (menit 3–4):** nama 90,77%, tag 100%, invalid/sliver 0, overlap 40. Tampilkan grup *Audit sekolah* dan *Koreksi analitis*. Tiga kelompok NPSN mengubah 921 → 916 kunci analisis tanpa menghapus fitur; bukan hitungan semua institusi unik. Untuk melihat layer tambahan, centang layer terkait dan klik kanan → *Zoom to Layer*.
5. **Kesimpulan (menit 4–5):** buka checklist dan [status per butir](FINALISASI.md); akhiri dengan pemisahan bukti institusi, ketidaksepakatan posisi dan akurasi absolut. Live demo lokal tersedia, URL GitHub Pages hasil final belum diverifikasi.

**Jawaban untuk pertanyaan CE90:** “Belum dapat dinilai. Kami memperoleh citra, tetapi belum memiliki verifikasi ketelitian dan pasangan titik homolog untuk pengujian sesuai toleransi. Desain awal tetap 17 label dari 100 dan 0 titik homolog dari 50; audit tambahan tidak mengubah angka itu.”
