"""Build the final evidence supplement without changing the frozen original study."""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from functools import lru_cache
from html import escape
from statistics import median

from pipeline.config import CLEAN, OUT, REF, ROOT, SEED, THRESHOLDS
from pipeline.evaluate import write_csv
from pipeline.metrics import classification, moran, position, stratified
from pipeline.school_audit import RegisterRows, name_key
from pipeline.spatial import TO_UTM

DEST = OUT/'finalisasi'
AUDIT = OUT/'audit_lanjutan'
IMAGERY = REF/'imagery_screening.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


@lru_cache(None)
def checked_source(relative, checksum):
    path = REF/relative
    if digest(path) != checksum:
        raise ValueError(f'Checksum berbeda: {relative}')
    return path


def registry():
    by_id = {}
    keys = defaultdict(set)
    pages = sorted((REF/'bulk').glob('register_*.html'))
    assert len(pages) == 63
    for page in pages:
        manifest = read(page.with_name(page.name+'.manifest.json'))
        path = page.relative_to(REF).as_posix()
        parser = RegisterRows()
        parser.feed(checked_source(path, manifest['sha256']).read_text(encoding='utf-8'))
        assert parser.rows
        for _, npsn, name, form, status, address, _ in parser.rows:
            by_id[npsn] = {'name': name, 'form': form, 'address': address,
                           'file': path, 'sha256': manifest['sha256'], 'url': manifest['source_url']}
            keys[name_key(name)].add(npsn)
    return by_id, keys


def quality_review(summary, features, by_id, keys):
    census = {r['osm_id']: r for r in read(OUT/'school_identity_census.json')}
    identity = {oid: next(iter(matches)) for oid, r in census.items()
                if (key := name_key(features[oid]['properties']['name']))
                and len(matches := keys.get(key, set())) == 1 and r['npsn'] in matches}
    groups = defaultdict(set)
    decisions = []
    for kind, filename in [('duplikasi', 'duplicate_candidates.csv'), ('overlap', 'overlap_investigation.csv')]:
        for row in rows(OUT/filename):
            a, b = (row[k] for k in ('id_a', 'id_b'))
            na, nb = identity.get(a), identity.get(b)
            same = bool(na and na == nb)
            different = bool(na and nb and na != nb)
            if same:
                groups[na].update((a,b))
                decision = 'Identitas sama; kelompokkan bagian, pertahankan geometri'
            elif different:
                decision = 'NPSN berbeda; bukan duplikat entitas. Batas persil belum dinilai'
            else:
                decision = 'Belum diputuskan: tidak ada dua kecocokan nama unik ke NPSN'
            out = {'jenis': kind, 'id_a': a, 'id_b': b, 'keputusan': decision,
                   'status': 'identitas_sama' if same else 'identitas_berbeda' if different else 'tertahan'}
            for side, n in [('a', na), ('b', nb)]:
                out[f'npsn_{side}'] = n
                for field in ['name', 'address', 'url', 'file', 'sha256']:
                    out[f'{field}_{side}'] = by_id[n][field] if n else ''
            decisions.append(out)
    write_csv(DEST/'keputusan_pasangan.csv', decisions, list(decisions[0]))

    # Entity grouping is non-destructive. One identical NPSN may have multiple legitimate pieces.
    group_keys = {}
    group_features = []
    for n, members in sorted(groups.items()):
        for oid in sorted(members):
            if oid in group_keys:
                raise ValueError(f'Conflicting entity keys: {oid}')
            group_keys[oid] = n
            group_features.append({'type': 'Feature', 'geometry': features[oid]['geometry'],
                                   'properties': {'osm_id': oid, 'npsn': n, 'registry_name': by_id[n]['name'],
                                                  'registry_url': by_id[n]['url']}})
    for suffix, types in [('titik', {'Point'}), ('area', {'Polygon','MultiPolygon'})]:
        save(DEST/f'kelompok_{suffix}.geojson', {'type': 'FeatureCollection', 'features':
             [f for f in group_features if f['geometry']['type'] in types]})

    entities = [{'osm_id': oid, 'entity_key': 'NPSN:'+group_keys[oid] if oid in group_keys else oid}
                for oid in features]
    write_csv(DEST/'indeks_entitas.csv', entities, list(entities[0]))
    assert len(entities) == summary['counts']['total']

    dup = Counter(row['status'] for row in decisions if row['jenis']=='duplikasi')
    over = Counter(row['status'] for row in decisions if row['jenis']=='overlap')
    completeness = summary['completeness']
    return {'feature_count_before': len(features), 'feature_count_after': len(features),
            'analysis_keys_before': len(features), 'analysis_keys_after': len({e['entity_key'] for e in entities}),
            'registry_groups': {n: sorted(g) for n,g in sorted(groups.items())},
            'duplicate_review': dict(dup), 'overlap_review': dict(over),
            'overlap_candidates_before_after': [summary['topology']['overlap_candidates']]*2,
            'sliver_candidates_before_after': [summary['topology']['sliver_candidates']]*2,
            'invalid_before_after': [summary['topology']['invalid_clean']]*2,
            'identical_geometry_groups': summary['topology']['duplicate_geometry_groups'],
            'name_before_after': [completeness['name_filled']]*2, 'name_pct': completeness['name_ratio_pct'],
            'tag_pct': 100*completeness['category_tag_filled']/len(features),
            'gap': summary['topology']['gap_status']}


def thematic(audit, by_id, features):
    all_rows = rows(AUDIT/'klasifikasi_104.csv')
    assert len(all_rows) == len({r['id'] for r in all_rows}) == len({r['npsn'] for r in all_rows})
    labels = audit['classification']['labels']
    for r in all_rows:
        checked_source(r['ref_file'], r['ref_sha256'])
        assert by_id[r['npsn']]['form'] == r['ref_form']
        assert features[r['id']]['properties']['tags']['amenity'] == r['osm_tag']
        # Older CSV field names differ only by case; use descriptive headers for Windows tools.
        r.pop('stratum_N')
        r.pop('stratum_n')
    assert classification([(r['ref_class'],r['category']) for r in all_rows], labels)['matrix'] == audit['classification']['matrix']
    sample = stratified(all_rows, 100, SEED)
    for r in sample:
        r['stratum_population'] = r.pop('stratum_N')
        r['stratum_sample'] = r.pop('stratum_n')
    write_csv(DEST/'klasifikasi_sampel_100.csv', sample, list(sample[0]))
    sample_result = classification([(r['ref_class'],r['category']) for r in sample], labels)
    sample_result['strata'] = dict(Counter(r['category'] for r in sample))
    changes = [{'id': r['id'], 'npsn': r['npsn'], 'nama_osm': r['osm_name'],
                'kelas_osm': r['category'], 'kelas_institusi_registri': r['ref_class'],
                'bentuk_registri': r['ref_form'], 'source_url': r['ref_url'], 'source_sha256': r['ref_sha256'],
                'decision': 'Kelas institusi turunan; tag/geometri OSM tidak diubah'}
               for r in all_rows if r['category'] != r['ref_class']]
    write_csv(DEST/'koreksi_label_institusi.csv', changes, list(changes[0]))
    adjusted = {r['id']: r for r in changes}
    save(DEST/'label_registri.geojson', {'type': 'FeatureCollection', 'features': [
        {'type':'Feature', 'properties': row, 'geometry': features[oid]['geometry']}
        for oid,row in adjusted.items()]})
    return {'census': audit['classification'], 'srs100': sample_result, 'seed': SEED,
            'annotation_changes': changes, 'mismatches_before': len(changes),
            'mismatches_after_against_used_registry': 0,
            'after_is_accuracy': False}


def relative(audit):
    sample = rows(AUDIT/'posisi_rel_50.csv')
    frame = rows(AUDIT/'posisi_rel_semua.csv')
    for r in frame:
        for source in ('bkad', 'pemko'):
            checked_source(r[source+'_file'], r[source+'_sha256'])
    ids = {r['id'] for r in frame}
    assert len(ids)==len(frame) and len({r['id'] for r in sample})==len(sample)
    assert all(r['id'] in ids for r in sample)

    xy = [TO_UTM(float(r['bkad_lon']),float(r['bkad_lat'])) for r in sample]
    delta = [(float(r['dx_m']),float(r['dy_m'])) for r in sample]
    for item, origin, (dx,dy) in zip(sample, xy, delta):
        end = TO_UTM(float(item['pemko_lon']), float(item['pemko_lat']))
        assert math.isclose(end[0]-origin[0], dx, abs_tol=1e-6)
        assert math.isclose(end[1]-origin[1], dy, abs_tol=1e-6)
    magnitudes = [math.hypot(*pair) for pair in delta]
    metric = position(delta)
    observed = audit['position_relative']
    assert math.isclose(metric['rmse_2d'],observed['rmse_2d'],rel_tol=1e-8)
    axes = {'dx': moran(xy, [a for a,_ in delta]), 'dy': moran(xy,[b for _,b in delta]),
            'magnitude': moran(xy, magnitudes)}
    result = {'n': len(sample), 'frame_n': len(frame), 'absolute_n': 0, 'absolute_ce90_m': None,
              'statistics': {k: v for k,v in observed.items() if k != 'census'},
              'median_dx': median(a for a,_ in delta), 'median_dy': median(b for _,b in delta),
              'moran_by_axis': axes, 'bonferroni_alpha_exploratory': .05/len(axes),
              'three_largest_squared_distance_share': sum(v*v for v in sorted(magnitudes)[-3:])/sum(v*v for v in magnitudes),
              'census_rmse_2d': observed['census']['rmse_2d']}
    return result


def imagery_summary():
    screening = read(IMAGERY)
    stats = Counter(r['source'] for r in screening['records']
                    if min(r.get('export',{}).get('value',{}).get('unique_rgb_values_per_channel',[0])) > 1)
    esri = [r | {'value': r['value'][0]} for r in screening['records']
            if r['source']=='Esri World Imagery' and r.get('value')]
    assert stats['FU_2011_KotaMedan']==stats['CTSRT_2019_SUMUT2']==3
    assert len(esri)==3
    return {'big_downloads': dict(stats), 'esri': [{'site':r['site'],'source_url':r['url'],
             'date':r['value']['SRC_DATE2'], 'gsd_m': float(r['value']['RESOLUTION (M)']),
             'metadata_accuracy_m':float(r['value']['ACCURACY (M)']),
             'objectid':r['value']['OBJECTID'], 'source':r['value']['SOURCE']} for r in esri],
             'source_file': IMAGERY.relative_to(ROOT).as_posix(), 'sha256': digest(IMAGERY),
             'accepted_homologous_points': 0}


def qgis_project(audit):
    from qgis.core import Qgis, QgsApplication, QgsProject, QgsVectorLayer
    app = QgsApplication([], False)
    app.initQgis()
    folder = ROOT/'qgis'
    project = QgsProject.instance()
    assert project.read(str(folder/'GeoMedan-SIG-2.qgz'))
    original = len(project.mapLayers())
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    group = project.layerTreeRoot().addGroup('Audit sekolah — posisi relatif dan klasifikasi')
    additions = {}
    for name, count in audit['layers'].items():
        path = folder/'audit-lanjutan.gpkg'
        layer = QgsVectorLayer(f'{path}|layername={name}', name, 'ogr')
        assert layer.isValid() and layer.featureCount()==count and layer.crs().authid()=='EPSG:32647'
        project.addMapLayer(layer, False)
        group.addLayer(layer).setItemVisibilityChecked(False)
        additions[name] = count
    qa = project.layerTreeRoot().addGroup('Koreksi analitis — fitur asli tetap')
    for name in ('kelompok_titik', 'kelompok_area', 'label_registri'):
        layer = QgsVectorLayer(str(DEST/f'{name}.geojson'), name, 'ogr')
        assert layer.isValid() and layer.featureCount()>0
        project.addMapLayer(layer, False)
        qa.addLayer(layer).setItemVisibilityChecked(False)
        additions[name] = layer.featureCount()
    destination = folder/'GeoMedan-Final.qgz'
    assert project.write(str(destination))
    assert project.read(str(destination))
    assert len(project.mapLayers()) == original+len(additions)
    assert all(layer.isValid() for layer in project.mapLayers().values())
    project.clear()
    return {'name': 'qgis/GeoMedan-Final.qgz', 'original_layer_count': original, 'added_layers': additions,
            'readback': 'PyQGIS offscreen; all layers valid', 'version': Qgis.QGIS_VERSION}


def main():
    DEST.mkdir(exist_ok=True)
    summary = read(OUT/'summary.json')
    audit = read(AUDIT/'ringkasan.json')
    assert summary['run_id']==audit['parent_run_id']
    for name, checksum in read(OUT/'checksums.json').items():
        assert digest(ROOT/name)==checksum, name
    for name, checksum in read(AUDIT/'checksums.json').items():
        assert digest(ROOT/name)==checksum, name
    features = {f['id']:f for f in read(CLEAN/'facilities.geojson')['features']}
    assert len(features) == 921
    by_id, keys = registry()
    assert len(by_id)==audit['registry_count']
    result = {'parent_run_id': summary['run_id'], 'counts':summary['counts'],
              'thresholds': THRESHOLDS,
              'baseline': {'labels':summary['evaluation']['classification']['n'],
                           'position':summary['evaluation']['position']['n']},
              'classification': thematic(audit, by_id, features),
              'position_relative': relative(audit),
              'quality': quality_review(summary, features, by_id, keys),
              'imagery': imagery_summary(), 'qgis': qgis_project(audit)}
    from scripts.finalization_report import publish
    publish(result)
    print('PASS: original and audit checksums, registry, paired coordinates and QGIS readback')


if __name__ == '__main__':
    main()
