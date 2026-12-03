"""Raw source preservation, endpoint fallback and acquisition manifests."""
import hashlib
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from .config import RAW, REF, RULES, prepare_dirs

ENDPOINTS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')

def overpass(query, name, refresh=False):
    path = RAW / (name+'.json')
    meta = RAW / (name+'.manifest.json')
    if path.exists() and meta.exists() and not refresh:
        raw = json.loads(path.read_text(encoding='utf-8'))
        manifest = json.loads(meta.read_text(encoding='utf-8'))
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest['sha256']:
            raise ValueError('Raw checksum mismatch: '+name)
        if manifest['query'] == query:
            return raw
    errors = []
    for endpoint in ENDPOINTS:
        try:
            req = urllib.request.Request(endpoint, data=urllib.parse.urlencode({'data': query}).encode(),
                headers={'User-Agent': 'GeoMedanSIG/2.0 academic research', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=210) as response:
                payload = response.read()
            raw = json.loads(payload)
            if raw.get('remark') or not raw.get('elements'):
                raise ValueError(raw.get('remark', 'Empty response'))
            path.write_bytes(payload)
            save_json(meta, {'source_url': endpoint, 'acquired_at': utc_now(), 'osm_base': raw.get('osm3s', {}).get('timestamp_osm_base'),
                'query': query, 'sha256': hashlib.sha256(payload).hexdigest(), 'license': 'ODbL-1.0', 'crs': 'EPSG:4326', 'failed_attempts': errors})
            print('Downloaded', name, len(raw['elements']), 'elements', flush=True)
            return raw
        except Exception as exc:
            errors.append({'url': endpoint, 'error': str(exc), 'time': utc_now()})
            print(endpoint, str(exc), flush=True)
            time.sleep(1)
    save_json(RAW / (name+'.failure.json'), errors)
    raise RuntimeError('All Overpass endpoints failed: '+name)

def acquire(refresh=False):
    prepare_dirs()
    search = overpass('[out:json][timeout:60];rel["boundary"="administrative"]["name"~"^(Kota )?Medan$"](3.3,98.4,4.1,99);out tags bb;', 'boundary_search', refresh)
    candidates = [r for r in search['elements'] if r.get('tags', {}).get('name') in ['Medan', 'Kota Medan']]
    if len(candidates) != 1:
        raise RuntimeError('Boundary ambiguous: inspect raw boundary search')
    relation = candidates[0]
    boundary = overpass(f'[out:json][timeout:180];rel({relation["id"]});out meta geom;', 'boundary_osm', refresh)
    b = relation['bounds']
    bbox = ','.join(str(b[k]) for k in ['minlat', 'minlon', 'maxlat', 'maxlon'])
    clauses = []
    for rules in RULES.values():
        for key, values in rules.items():
            clauses.append(f'nwr["{key}"~"^({"|".join(values)})$"]({bbox});')
    # bbox acquisition followed by exact polygon clip includes features crossing the boundary.
    query = '[out:json][timeout:180];('+''.join(clauses)+');out meta geom;'
    facilities = overpass(query, 'facilities_osm', refresh)
    return boundary, facilities

def acquire_references(refresh=False):
    """Official source register; no automatic promotion to ground truth."""
    sources = [
        ('medan_geoportal', 'https://geoportal.medan.go.id/main/katalog', 'Pemko Medan', 'Batas administrasi dan layer instansi; unduhan dan lisensi perlu ditinjau.'),
        ('medan_bappeda', 'https://bappeda.medan.go.id/sipola/index.html', 'Bappeda Kota Medan', 'Peta RTRW dan administrasi; bukan bukti ketelitian posisi fasilitas.'),
        ('kemendikdasmen', 'https://referensi.data.kemendikdasmen.go.id/pendidikan/dikdas/076000/2', 'Kemendikdasmen', 'Daftar satuan pendidikan; kecocokan NPSN, objek, tanggal dan ketelitian perlu verifikasi.'),
        ('big', 'https://tanahair.indonesia.go.id/portal-web', 'Badan Informasi Geospasial', 'Kandidat referensi RBI/ortofoto; ketelitian dan izin unduh belum diverifikasi.'),
    ]
    registry = []
    for key, url, agency, note in sources:
        path = REF / (key+'.html')
        metadata = REF / (key+'.json')
        if metadata.exists() and not refresh:
            registry.append(json.loads(metadata.read_text(encoding='utf-8')))
            continue
        entry = {'id': key, 'url': url, 'agency': agency, 'checked_at': utc_now(), 'role': 'candidate_only',
                 'independent_geometry_verified': False, 'accepted_for_metrics': False, 'note': note,
                 'license': 'Belum dikonfirmasi; sumber ditautkan, bukan dianggap data terbuka.'}
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 GeoMedan research'})
            with urllib.request.urlopen(req, timeout=30) as response:
                payload = response.read()
                entry['http_status'] = response.status
            path.write_bytes(payload)
            entry['sha256'] = hashlib.sha256(payload).hexdigest()
            entry['status'] = 'Halaman diakses; dataset dan ketelitian belum disahkan'
        except Exception as exc:
            entry['status'] = 'Akses otomatis gagal'
            entry['error'] = str(exc)
        save_json(metadata, entry)
        registry.append(entry)
    save_json(REF / 'registry.json', registry)
    return registry

if __name__ == '__main__':
    acquire()
    acquire_references()
