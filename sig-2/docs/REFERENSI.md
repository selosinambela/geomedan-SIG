# Referensi independen dan kelayakan ground truth

Pemeriksaan awal: **2 Desember 2026**, diperbarui **3 Desember 2026**. Bukti terbaru dan cakupannya tercantum di [audit penelitian](./AUDIT-PENELITIAN.md), [daftar referensi diterima](../outputs/references_accepted.csv) dan [summary.json](../outputs/summary.json). Registri awal di bawah mendokumentasikan penelusuran awal, bukan daftar seluruh referensi yang diterima.

## Bukti tambahan yang diperiksa

- Batas resmi BIG edisi Juni 2026: [manifest unduhan](../data/references/big_medan_boundary.manifest.json), [hasil perbandingan](../outputs/quality_investigation.json). Kode wilayah 12.71 dan nama Kota Medan cocok; referensi batas bukan ICP fasilitas.
- Pencarian seluruh 150 sampel didokumentasikan dalam [daftar tindak lanjut](../data/references/sample_reference_search.json). Sebanyak 44 sampel pendidikan dicari di portal resmi dan 23 menghasilkan kandidat; sebagian hasil ambigu atau berada di luar wilayah. Kandidat tidak diterima otomatis.
- **SMP Santo Thomas 1, way/1026671819:** [registri resmi NPSN 10211008](https://referensi.data.kemendikdasmen.go.id/satpen/detail/10211008). Nama, Jl. S. Parman No.109, kode pos 20112 dan website cocok dengan objek sampel. Registri menyebut SMP, status aktif, tanpa tanggal akhir izin; dokumen operasional diunggah 20 Mei 2026. Kelas Pendidikan diterima berdasarkan penelaahan dokumen oleh Codex, bukan survei lapangan. Tanggal unggah dicatat sebagai tanggal dokumen, bukan tanggal pengukuran. Geometri footprint dan ketelitian koordinat belum disahkan.
- Bukti lokal dan SHA-256 tercantum dalam [referensi diterima](../outputs/references_accepted.csv). Koordinat portal tidak digunakan untuk RMSE karena ketelitian dan definisi titik homolog tidak tersedia.
- [Log akses](../data/references/research_attempts.json) mencatat endpoint lama pendidikan HTTP 404 serta direktori DATABASE BIG yang meminta token. Endpoint pencarian pendidikan baru berhasil diakses. Daftar layanan BANGUNANDANFASUM yang diperiksa tidak menawarkan layanan Medan/Sumatera Utara dengan bukti ketelitian yang dibutuhkan.

Masih diperlukan 83 label poligon dan 50 referensi titik yang sah. Statistik subset yang berhasil dicocokkan tidak mewakili populasi. Data berulang untuk presisi, bukti tahun, serta keputusan semantik overlap/duplikasi tetap diperlukan.

Bukti administratif membantu memeriksa identitas dan kategori. Bukti tersebut tidak otomatis membuktikan ketelitian koordinat, batas fasilitas, kondisi saat snapshot OSM 2026, maupun independensi asal geometri. Dua salinan data OSM tetap merupakan satu sumber.

## Hasil penelusuran

| Sumber | Bukti yang tersedia | Pemakaian yang sah saat ini |
|---|---|---|
| [Kemendikdasmen: SMAN 2 Medan](https://referensi.data.kemendikdasmen.go.id/tabs.php?npsn=10210853) | NPSN 10210853, identitas, alamat, dan koordinat pada indeks halaman | Kandidat pencocokan identitas. Akses langsung gagal; tanggal, datum, ketelitian dan titik acuan koordinat belum diketahui. |
| [Daftar satuan pendidikan Medan Polonia](https://referensi.data.kemendikdasmen.go.id/snpmb/site/akreditasi?wilayah=076008++) | NPSN SMAN 1 dan SMAN 2 Medan | Kandidat label pendidikan; bukan batas poligon. Konten indeks telah diperiksa, akses langsung belum berhasil. |
| [Daftar pendidikan yang memuat SMAN 3 Medan](https://referensi.data.kemendikdasmen.go.id/snpmb/site/akreditasi?wilayah=076014++) | NPSN 10210856 | Kandidat identitas; perlu alamat dan kondisi terbaru. |
| [Profil RSUP H. Adam Malik, Kemenkes](https://keslan.kemkes.go.id/uptkami/detail/11) | Identitas rumah sakit kelas A dan alamat Bunga Lau No.17 | Mendukung pemeriksaan kategori kesehatan; belum menyediakan ICP atau footprint terukur. |
| [Daftar RS peserta JKMB, Pemko Medan](https://portal.medan.go.id/menu/pemerintahan/daftar-rumah-sakit-dalam-kota-medan-yang-melayani-program-jkmb) | PDF dengan **44 nama RS** | Inventaris pembanding khusus peserta JKMB; bukan denominator semua fasilitas kesehatan. [Salinan PDF](https://portal.medan.go.id/storage/files/6/DAFTAR_RUMAH_SAKIT_MELAYANI_PROGRAM_JKMB/Daftar_Rumah_Sakit_Kota_Medan_Yang_Melayani_JKMB.pdf). |
| Kemenhub KM 109/2019 | Terminal Amplas dan Pinang Baris, alamat dan koordinat, lampiran halaman 5–6 | Referensi lokasi administratif tahun 2019; belum sah untuk RMSE. [Salinan PDF](https://jdih.dephub.go.id/api/media?data=Aph2v4cib8v6R1zKRmmG5M8gdu9U7eoOU4J9OUK8OYza4E1BnTJ7x0i8m0jweyernn4ZBYZXB9FOV8hf5YMegx4G48h9b9h3wPB8Vyb6skLbXl2ugF6NOGPkd9KcDsGshHeC0sJ5HlnJnKrH61ljqRvalzKf7jB0LJ9L514mYaSweAhD8MsN46lHHFQGAhXynmby3g2z9lKAU8dBY0XvzPOUb5iZ), URL resmi dan SHA-256 ada dalam registri. |
| [Berita taman, Pemko Medan, 12 Oktober 2022](https://portal.medan.go.id/berita/ruang-publik-kian-bersih-warga-makin-ramai-berkunjung__read2217.html) | Taman Beringin dan Ahmad Yani sebagai ruang publik | Kandidat identitas dan kelas ruang terbuka; perlu pembaruan kondisi dan batas. |
| [LKjIP tabel pengelolaan RTH 2023, PPID Medan](https://ppid.medan.go.id/storage/dokumen/LIgFi9Dg4aDYyY1u7SswXUJgBR5ybHHLYclPVfDg.pdf) | Indeks tabel memuat taman, alamat dan luas administratif | Penemuan sumber saja; akses PDF langsung gagal, angka luas belum digunakan dalam analisis. |
| [Indeks RBI BIG](https://geoportal.big.go.id/indekspetarbi/) | Portal resmi dengan filter wilayah, skala, tahun, metode | Kandidat produk referensi; belum ada lembar Medan atau ortofoto dengan ketelitian yang disahkan. |
| [Publikasi BIG tentang Kebijakan Satu Peta](https://www.big.go.id/uploads/ebook/EBookGeospasial/2/FAIsi_KEBIJAKANSATUPETA-REV-nwd.pdf) | Rujukan tabel BIG 2018 dan hubungan CE90 dengan RMSEr | Rujukan metodologi; bukan bukti hasil pengukuran. |

Kedua PDF disimpan tanpa mengganti isinya; hash SHA-256 dicatat. Dokumen referensi tidak diberi lisensi ODbL secara otomatis. Izin untuk redistribusi luas dan produk turunan perlu mengikuti ketentuan pemilik sumber. Halaman yang memuat kontak pribadi tidak disalin; registri hanya memuat data fasilitas.

## Kandidat pencocokan dengan akuisisi OSM aktual

Kandidat berikut ditemukan pada data mentah yang baru diakuisisi, bukan 31 objek lama. Daftar ini **bukan sampel tervalidasi** dan tidak digunakan untuk membentuk confusion matrix.

| Referensi | Kandidat ID OSM | Status |
|---|---|---|
| SMAN 1 Medan | way/1257058768 | Nama cocok; NPSN/alamat dan tahun perlu diperiksa |
| SMAN 2 Medan | node/577493625 dan way/629308304 | Titik dan poligon bisa mewakili fasilitas sama; perlu keputusan objek |
| SMAN 3 Medan | way/998417353 | Kandidat berdasarkan nama |
| RSUP H. Adam Malik | way/275295457 | Kandidat berdasarkan nama |
| Terminal Amplas | node/2170570714 dan node/12299728929 | Lebih dari satu objek terminal; perlu audit duplikasi dan lokasi |
| Terminal Pinang Baris | Belum disahkan | Jangan menyamakan simpang atau halte terdekat dengan terminal |
| Taman Beringin | way/427989426 | Kandidat berdasarkan nama |
| Taman Ahmad Yani | relation/7148314 | Kandidat multipolygon; batas belum diverifikasi |
| Taman KONI Gajah Mada | way/316746852 dan way/337026960 | Nama mirip; alamat dan bentuk objek perlu diperiksa |

Koordinat resmi Terminal Amplas (3.539207, 98.718201), Pinang Baris (3.588932, 98.610151), serta koordinat pada indeks SMAN 2 Medan disimpan sebagai **koordinat sumber yang belum diterima**. Angka tersebut bukan koordinat buatan. Datum, definisi titik, metode dan ketelitiannya belum terbukti, sehingga tidak direproyeksi sebagai ICP dan tidak dipakai menghasilkan residual atau RMSE. Banyak angka desimal tidak membuktikan ketelitian.

## Prosedur penerimaan referensi

1. Bekukan sampel titik dan poligon dari pipeline. Label independen dikumpulkan untuk sampel tersebut; jangan memilih hanya fasilitas yang mudah dicocokkan atau jelas benar.
2. Cocokkan ID resmi, nama, alamat dan geometri fasilitas. Pisahkan gedung, kampus, gerbang, halte, dan terminal; semuanya dapat memiliki koordinat berbeda meskipun nama mirip.
3. Catat sumber asli, tanggal pengamatan, tanggal akses, peninjau, bukti, metode, CRS/datum, estimasi ketelitian dan keputusan penerimaan. Simpan salinan berizin beserta hash.
4. Untuk posisi, gunakan titik homolog yang jelas pada OSM dan referensi, misalnya sudut bangunan atau gerbang yang sama. Survei GNSS memerlukan metode dan estimasi ketelitian. Citra memerlukan tanggal, resolusi, akurasi geolokasi, dan lisensi; basemap visual saja belum memadai.
5. Untuk tematik, tetapkan kategori dari sumber independen dengan definisi operasional yang sama. Simpan label awal sebelum membandingkan hasil uji dan selesaikan kasus ambigu.
6. Sesuaikan epoch sumber dengan objek penelitian; perubahan lokasi, fungsi, pemekaran, renovasi dan pergeseran batas harus dicatat.
7. Hitung metrik hanya dari pasangan yang diterima. Laporkan jumlah valid per strata dan kekurangan sampel. Referensi sebagian tidak membuktikan kelengkapan populasi.
8. Periksa bahwa referensi tidak menyalin OSM. Nama penerbit pemerintah tidak cukup untuk menyimpulkan lineage koordinat; minta metadata jika tidak tersedia.

## Pekerjaan yang masih perlu dilakukan

- Unduh daftar pendidikan terbaru beserta ID dan cakupan resmi; akses lama Kemendikdasmen tidak selalu berfungsi.
- Minta data fasilitas dan metadata posisi/temporal dari Dinas Pendidikan, Dinas Kesehatan, Dinas Perhubungan dan pengelola RTH.
- Unduh produk BIG untuk AOI Medan lalu cek skala, tahun, datum dan ketelitian yang tercantum; portal indeks bukan produk pengukuran.
- Kumpulkan atau verifikasi minimal 50 titik homolog dan label 100 poligon sesuai sampel. Jika fasilitas tertentu tidak memiliki poligon asli, jangan menggambar poligon sintetis untuk memenuhi kuota.
- Tinjau dua kandidat Terminal Amplas, titik/poligon SMAN 2, serta dua kandidat Gajah Mada sebelum mencatat kecocokan.
- Jangan mengklaim OA 100% dari beberapa nama yang cocok, kelulusan CE90 dari lokasi portal, atau completeness semua fasilitas dari 44 RS peserta JKMB.

