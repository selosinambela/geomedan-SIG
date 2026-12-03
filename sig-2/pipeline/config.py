from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
CLEAN = ROOT / 'data' / 'clean'
REF = ROOT / 'data' / 'references'
OUT = ROOT / 'outputs'
CATEGORIES = ['Pendidikan', 'Kesehatan', 'Transportasi', 'Ruang Terbuka']
COLORS = ['#007F73', '#4A6491', '#AC642B', '#6C813E']
RULES = {
    'Pendidikan': {'amenity': ['school', 'kindergarten', 'college', 'university']},
    'Kesehatan': {'amenity': ['hospital', 'clinic', 'doctors', 'dentist', 'pharmacy'], 'healthcare': ['hospital', 'clinic', 'doctor', 'dentist', 'pharmacy', 'centre']},
    'Transportasi': {'amenity': ['bus_station', 'ferry_terminal'], 'railway': ['station', 'halt'], 'highway': ['bus_stop'], 'public_transport': ['station', 'platform'], 'aeroway': ['aerodrome', 'terminal']},
    'Ruang Terbuka': {'leisure': ['park', 'garden', 'playground', 'recreation_ground'], 'landuse': ['recreation_ground'], 'place': ['square']},
}
THRESHOLDS = {
    'oa_pct': 85, 'kappa': 0.8, 'ce90_m': 2.5, 'map_scale': 5000,
    'completeness_pct': 95, 'invalid_geometry': 0,
    'sliver_screen_m2': 1, 'overlap_screen_m2': 1,
    'basis': 'Contoh ambang materi dosen; usulan desain studi, bukan sertifikasi standar OSM.',
}
SEED = 42
QUALITY_PROTOCOL = [
    {'dimension':'Akurasi','criterion':'CE90 ≤2,5 m (bersyarat); OA ≥85%; Kappa ≥0,80','method':'50 titik fisik homolog dan 100 poligon berlabel independen; periksa ketidakpastian dan cakupan referensi'},
    {'dimension':'Presisi','criterion':'Usulan studi: SD pengukuran berulang ≤1 m per sumbu','method':'Minimal dua sesi independen pada titik fisik tetap. Batas 1 m memberi CE90 sekitar 2,146 m hanya pada error normal sirkular tanpa bias; presisi tidak membuktikan akurasi'},
    {'dimension':'Kelengkapan','criterion':'≥95% pada setiap atribut wajib: nama dan tag kategori','method':'Laporkan setiap atribut serta gabungan; atribut pilihan terpisah; inventaris kota memerlukan denominator resmi'},
    {'dimension':'Konsistensi','criterion':'0 overlap/sliver yang dikonfirmasi melanggar aturan layer','method':'Tinjau semua kandidat; kontainmen kampus dapat sah; gap tidak berlaku pada fasilitas diskret'},
    {'dimension':'Validitas','criterion':'0 geometri invalid; 0 pelanggaran domain kategori, format ID, sumber dan urutan waktu','method':'GEOS dan pemeriksaan atribut otomatis; kebenaran isi tetap memerlukan referensi'},
    {'dimension':'Ketepatan waktu','criterion':'Usulan studi: bukti kondisi dalam 12 bulan dari snapshot, atau bukti eksplisit tidak berubah','method':'Tanggal akses/edit bukan tanggal pengamatan. Catat tanggal pengamatan, perubahan dan alasan temporal_match'},
    {'dimension':'Keunikan','criterion':'0 duplikasi entitas yang dikonfirmasi, setelah semua kandidat ditinjau','method':'Cocokkan identitas instansi/alamat, node dan area; simpan keputusan tanpa menghapus data mentah'},
]

def classify(tags):
    matches = [category for category, rules in RULES.items()
               if any(tags.get(key) in values for key, values in rules.items())]
    return matches

def prepare_dirs():
    for directory in [RAW, CLEAN, REF, OUT, OUT / 'charts', ROOT / 'qgis']:
        directory.mkdir(parents=True, exist_ok=True)
