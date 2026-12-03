"""Run with QGIS's bundled Python: acquisition -> GIS -> evaluation -> exports."""
import argparse
import hashlib
import json
from collections import Counter
from .config import ROOT, RAW, CLEAN, REF, OUT, CATEGORIES, RULES, THRESHOLDS, QUALITY_PROTOCOL, prepare_dirs
from .acquire import acquire, acquire_references, save_json, utc_now
from .spatial import clean, feature, topology, completeness
from .evaluate import sample_and_evaluate, write_csv
from .qgis_export import export_qgis
from .publish import publish
from .quality_audit import audit
from .research import acquire_official
from .bulk_findings import load_bulk, review_pairs
from .school_audit import school_audit

def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--offline', action='store_true', help='Require existing raw data and reference registry; no network')
    args = parser.parse_args()
    if args.refresh and (RAW/'study_population.json').exists():
        raise ValueError('Snapshot penelitian dibekukan. Akuisisi baru harus dilakukan pada versi studi terpisah; raw 921 objek tidak ditimpa.')
    prepare_dirs()
    if args.offline:
        boundary_raw = json.loads((RAW / 'boundary_osm.json').read_text(encoding='utf-8'))
        raw = json.loads((RAW / 'facilities_osm.json').read_text(encoding='utf-8'))
        refs = json.loads((REF / 'registry.json').read_text(encoding='utf-8'))
    else:
        boundary_raw, raw = acquire(args.refresh)
        refs = acquire_references(args.refresh)
        acquire_official(args.refresh)
    # Check immutable input hashes even for offline runs.
    for key in ['boundary_osm', 'facilities_osm']:
        manifest = json.loads((RAW / (key+'.manifest.json')).read_text(encoding='utf-8'))
        assert hashlib.sha256((RAW / (key+'.json')).read_bytes()).hexdigest() == manifest['sha256'], key+' checksum mismatch'
    manifest = json.loads((RAW / 'facilities_osm.manifest.json').read_text(encoding='utf-8'))
    print('Processing original geometries...', flush=True)
    records, boundary, excluded, history, raw_invalid = clean(boundary_raw, raw, manifest)
    frozen_path=RAW/'study_population.json'
    if frozen_path.exists():
        frozen=json.loads(frozen_path.read_text(encoding='utf-8'))
        current={r['id']:hashlib.sha256(json.dumps(feature(r)['geometry'],sort_keys=True,separators=(',',':')).encode()).hexdigest() for r in records}
        if current!=frozen['geometry_sha256_by_id']:
            raise ValueError('Frozen research population changed. Review a new study version explicitly; 921-object snapshot cannot be silently replaced.')
    quality = topology(records)
    comp = completeness(records)
    investigation = audit(records, boundary, quality)
    evaluation = sample_and_evaluate(records)
    bulk = load_bulk(records, evaluation['accepted_evidence'])
    if bulk:
        review_pairs(bulk)
    school = school_audit(records)
    point_ids, polygon_ids = set(evaluation['sampling']['point_ids']), set(evaluation['sampling']['polygon_ids'])
    for record in records:
        record['sample_position'] = record['id'] in point_ids
        record['sample_classification'] = record['id'] in polygon_ids
    if not args.offline:
        from .candidate_search import discover
        discover(records)
    fc = lambda features: {'type': 'FeatureCollection', 'features': features}
    collection = fc([feature(r) for r in records])
    save_json(CLEAN / 'facilities.geojson', collection)
    save_json(CLEAN / 'boundary.geojson', fc([boundary]))
    predicates = {
        'points': lambda r: r['geometry_type'] == 'Point',
        'polygons': lambda r: r['geometry_type'] in ['Polygon', 'MultiPolygon'],
        'lines': lambda r: r['geometry_type'] in ['LineString', 'MultiLineString'],
        'sample_points': lambda r: r['id'] in point_ids,
        'sample_polygons': lambda r: r['id'] in polygon_ids,
        'position_errors': lambda r: 'error_m' in r,
    }
    for name, predicate in predicates.items():
        save_json(CLEAN / (name+'.geojson'), fc([feature(r) for r in records if predicate(r)]))
    save_json(CLEAN / 'topology_overlaps.geojson', fc([{'type': 'Feature', 'properties': {k:v for k,v in x.items() if k != 'geometry'}, 'geometry': x['geometry']} for x in quality['overlaps']]))
    save_json(OUT / 'processing_exclusions.json', excluded)
    save_json(OUT / 'processing_history.json', history)
    save_json(OUT / 'topology.json', quality)
    write_csv(OUT / 'facilities.csv', [{**r, 'tags_json': json.dumps(r['tags'], ensure_ascii=False)} for r in records],
              ['id', 'name', 'verified_name', 'verified_address', 'category', 'geometry_type', 'area_m2', 'source_url', 'acquired_at', 'osm_timestamp', 'license', 'crs', 'clipped', 'repaired', 'validation_status', 'tags_json'])
    source_hash = manifest['sha256']
    code_hash = hashlib.sha256(b''.join(p.name.encode()+p.read_bytes() for p in sorted((ROOT/'pipeline').glob('*.py')))).hexdigest()
    evidence_hash = hashlib.sha256(b''.join(p.relative_to(REF).as_posix().encode()+p.read_bytes() for p in sorted(REF.rglob('*')) if p.is_file())).hexdigest()
    run_hash = hashlib.sha256((source_hash+code_hash+evidence_hash).encode()+(RAW/'boundary_osm.json').read_bytes()+(REF/'observations.csv').read_bytes()).hexdigest()
    summary = {
        'title': 'GeoMedan SIG 2.0 — Evaluasi Akurasi dan Kualitas Data Spasial Fasilitas Publik Kota Medan',
        'generated_at': utc_now(), 'run_id': run_hash[:12], 'dataset_sha256': source_hash, 'analysis_code_sha256': code_hash,
        'source': manifest, 'boundary': boundary['properties'], 'category_rules': RULES, 'thresholds': THRESHOLDS, 'quality_protocol':QUALITY_PROTOCOL,
        'counts': {'total': len(records), 'raw': len(raw['elements']), 'excluded': len(excluded),
            'points': sum(predicates['points'](r) for r in records), 'polygons': sum(predicates['polygons'](r) for r in records),
            'lines': sum(predicates['lines'](r) for r in records), 'multipolygons': sum(r['geometry_type'] == 'MultiPolygon' for r in records),
            'categories': {c: sum(r['category'] == c for r in records) for c in CATEGORIES},
            'clipped': sum(r['clipped'] for r in records), 'repaired': sum(r['repaired'] for r in records),
            'category_conflicts': sum(r['category_conflict'] for r in records)},
        'raw_invalid': raw_invalid, 'completeness': comp, 'investigation': investigation, 'bulk_references':bulk, 'school_audit':school, 'reference_evidence_sha256':evidence_hash,
        'topology': {k:v for k,v in quality.items() if k not in ['overlaps', 'slivers', 'polygon_duplicates', 'duplicate_groups']},
        'evaluation': evaluation, 'reference_registry': refs,
        'reference_search': {k:v for k,v in json.loads((REF/'sample_reference_search.json').read_text(encoding='utf-8')).items() if k!='results'} if (REF/'sample_reference_search.json').exists() else None,
        'audit': [
            {'dimension': 'Akurasi', 'weight': 25, 'score': None, 'status': evaluation['status'], 'evidence': f"{evaluation['classification']['n']}/100 kelas dan {evaluation['position']['n']}/50 posisi diterima. Bukti belum mencukupi untuk keputusan keseluruhan."},
            {'dimension': 'Kelengkapan', 'weight': 20, 'score': None, 'status': comp['decision'], 'evidence': f"Nama {comp['name_ratio_pct']:.2f}%; gabungan {comp['ratio_pct']:.2f}%. Tag kategori lengkap karena seleksi. Inventaris populasi tidak diketahui."},
            {'dimension': 'Konsistensi', 'weight': 15, 'score': None, 'status': 'Perlu tinjauan', 'evidence': f"{quality['overlap_candidates']} kandidat overlap; gap tidak berlaku."},
            {'dimension': 'Validitas', 'weight': 15, 'score': None, 'status': 'Pemeriksaan otomatis selesai', 'evidence': f"{quality['invalid_clean']} geometri invalid; {investigation['attribute_issue_count']} pelanggaran format ID, domain kategori, sumber dan waktu. Bukan pengesahan kebenaran isi."},
            {'dimension': 'Presisi', 'weight': 10, 'score': None, 'status': 'Belum diuji', 'evidence': 'Tidak tersedia pengukuran berulang independen.'},
            {'dimension': 'Ketepatan waktu', 'weight': 10, 'score': None, 'status': 'Metadata tersedia', 'evidence': 'Tanggal edit OSM bukan tanggal survei; kesesuaian waktu diperiksa per referensi yang diterima, belum mencakup seluruh sampel.'},
            {'dimension': 'Keunikan', 'weight': 5, 'score': None, 'status': 'Perlu tinjauan entitas', 'evidence': f"ID unik; {investigation['duplicate_candidates']} pasangan kandidat berdasarkan nama/jarak atau node di dalam area; tidak dihapus otomatis."},
        ],
        'audit_score': None,
        'limitations': [
            'OSM tidak menjamin seluruh fasilitas telah terpetakan; jumlah objek tidak sama dengan jumlah institusi unik.',
            'Batas OSM dibandingkan dengan referensi BIG bila tersedia; selisih dicatat tanpa mengganti populasi studi. Perbandingan bukan pengesahan hukum batas.',
            'Definisi kategori memakai tag OSM; akses publik, operasional dan jenis kepemilikan belum selalu tercatat.',
            'Referensi independen dengan ketelitian posisi dan tahun yang sesuai belum mencukupi; tidak ada klaim lulus akurasi.',
            'Sampel berstrata mendekati seimbang; OA tanpa bobot hanya berlaku pada sampel yang divalidasi.',
            'Overlap dan sliver merupakan kandidat QA. Gap bukan aturan yang sesuai untuk fasilitas diskret.',
            'Timestamp OSM adalah waktu perubahan basis data, bukan bukti kemutakhiran kondisi lapangan.',
        ],
        'recommendations': [
            'Tinjau batas terhadap data Pemko/BIG serta dokumentasikan versi dan izin penggunaan.',
            'Verifikasi 100 poligon sampel menggunakan sumber independen dan definisi kelas yang sama.',
            'Survei atau pilih 50 titik fisik homolog dengan ketelitian referensi diketahui; catat bukti dan tanggal.',
            'Periksa nama kosong, konflik kategori, pasangan overlap dan kelompok geometri identik sebelum koreksi.',
            'Terapkan protokol presisi dan ketepatan waktu yang diusulkan, lengkapi bukti referensi, jalankan ulang pipeline, lalu perbarui kesimpulan dan publikasi.',
        ],
    }
    print('Exporting GeoPackage and QGIS project...', flush=True)
    summary['qgis'] = export_qgis()
    save_json(OUT / 'quality_investigation.json', investigation)
    publish(summary, records, boundary, collection)
    # Metadata includes source lineage and all rules, without pretending ISO certification.
    save_json(OUT / 'metadata.json', {k:v for k,v in summary.items() if k not in ['evaluation', 'audit']})
    products = [p for folder in [CLEAN, OUT, ROOT/'qgis'] for p in folder.rglob('*') if p.is_file() and p.name != 'checksums.json' and not p.name.endswith(('-wal', '-shm', '.qgz~'))]
    save_json(OUT / 'checksums.json', {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in products})
    print(json.dumps({'counts': summary['counts'], 'samples': [len(point_ids), len(polygon_ids)], 'references': evaluation['references'], 'qgis': summary['qgis']}, ensure_ascii=True, indent=2), flush=True)

if __name__ == '__main__':
    main()
