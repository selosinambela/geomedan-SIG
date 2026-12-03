"""Sampling and evidence-gated evaluation. Blank references are never zeros."""
import csv
import json
import math
from collections import Counter
from datetime import date
from .config import CATEGORIES, REF, OUT, SEED, THRESHOLDS
from .metrics import stratified, classification, position, moran
from .spatial import TO_UTM
from .design import OUTSIDE, design_estimates, residual_diagnostics
from .evidence import check_evidence

REFERENCE_FIELDS = ['kind', 'id', 'reference_class', 'reference_lon', 'reference_lat',
                    'source_url', 'source_date', 'accuracy_m', 'independent', 'homologous',
                    'temporal_match', 'reviewer', 'decision', 'notes', 'evidence_file', 'evidence_sha256',
                    'evidence_kind', 'source_crs', 'point_definition', 'accuracy_definition', 'survey_method', 'instrument_id', 'source_date_role']

def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)

def sample_and_evaluate(records):
    points = stratified([r for r in records if r['geometry_type'] == 'Point'], 50, SEED)
    polygons = stratified([r for r in records if r['geometry_type'] in ['Polygon', 'MultiPolygon']], 100, SEED)
    rows = []
    for kind, sample in [('position', points), ('classification', polygons)]:
        for r in sample:
            row = {'kind': kind, 'id': r['id'], 'category': r['category'], 'name': r['name'],
                   'source_url': r['source_url'], 'stratum_population': r['stratum_N'], 'stratum_sample': r['stratum_n'],
                   'inclusion_probability': r['inclusion_probability'], 'seed': SEED}
            if kind == 'position':
                row.update(lon=r['geometry'].x, lat=r['geometry'].y)
            rows.append(row)
    write_csv(OUT / 'samples.csv', rows, ['kind', 'id', 'category', 'name', 'lon', 'lat', 'source_url', 'stratum_population', 'stratum_sample', 'inclusion_probability', 'seed'])
    template = [{**dict.fromkeys(REFERENCE_FIELDS, ''), 'kind': r['kind'], 'id': r['id']} for r in rows]
    write_csv(OUT / 'reference_template.csv', template, REFERENCE_FIELDS)
    # User-maintained observations are separate; regeneration never overwrites them.
    reference_path = REF / 'observations.csv'
    if not reference_path.exists():
        write_csv(reference_path, [], REFERENCE_FIELDS)
    with reference_path.open(encoding='utf-8-sig', newline='') as stream:
        observations = list(csv.DictReader(stream))
    frequencies = Counter((r.get('kind'), r.get('id')) for r in observations)
    by_key = {(r['kind'], r['id']): r for r in rows}
    identities = {r['id']: r for r in records}
    accepted, rejected, keys, pairs, residuals, xy = [], [], set(), [], [], []
    for observation in observations:
        key = (observation.get('kind'), observation.get('id'))
        reasons = []
        if key not in by_key:
            reasons.append('Not a current sample')
        if frequencies[key] > 1:
            reasons.append('Duplicate reference identity')
        keys.add(key)
        for flag in ['independent', 'temporal_match']:
            if observation.get(flag) != 'yes':
                reasons.append(flag+' must be yes with evidence')
        if observation.get('decision') != 'accepted' or not observation.get('reviewer', '').strip():
            reasons.append('Reviewer acceptance missing')
        url = observation.get('source_url', '')
        reasons.extend(check_evidence(observation, REF))
        if not observation.get('source_date') or not observation.get('notes', '').strip():
            reasons.append('Source date and matching evidence required')
        try:
            if date.fromisoformat(observation.get('source_date', '')) > date.today():
                reasons.append('Source date is in the future')
        except ValueError:
            reasons.append('Source date must be ISO YYYY-MM-DD')
        if reasons:
            rejected.append(dict(observation, reasons='; '.join(reasons)))
            continue
        r = identities[key[1]]
        if key[0] == 'classification':
            if observation.get('reference_class') not in CATEGORIES+[OUTSIDE]:
                rejected.append(dict(observation, reasons='Invalid reference class'))
                continue
            pairs.append((observation['reference_class'], r['category']))
            r['reference_class'] = observation['reference_class']
            r['classification_correct'] = observation['reference_class'] == r['category']
        else:
            try:
                lon, lat, accuracy = (float(observation[k]) for k in ['reference_lon', 'reference_lat', 'accuracy_m'])
                if not (all(map(math.isfinite, [lon, lat, accuracy])) and 96 <= lon <= 102 and 0 <= lat <= 10 and 0 < accuracy < THRESHOLDS['ce90_m']):
                    raise ValueError('Reference coordinates/accuracy outside admissible bounds')
                if observation.get('homologous') != 'yes':
                    raise ValueError('Same physical point must be confirmed')
                if any(not observation.get(k,'').strip() for k in ['source_crs','point_definition','accuracy_definition']):
                    raise ValueError('Original CRS, point definition and accuracy statistic required')
                x, y = TO_UTM(lon, lat)
                dx, dy = x-r['projected'].x, y-r['projected'].y
            except (ValueError, KeyError) as exc:
                rejected.append(dict(observation, reasons=str(exc)))
                continue
            residuals.append((dx, dy))
            xy.append((r['projected'].x, r['projected'].y))
            r.update(reference_lon=lon, reference_lat=lat, dx_m=dx, dy_m=dy, error_m=math.hypot(dx, dy))
        r['validation_status'] = 'Referensi diterima penelaah'
        r['reference_source'] = url
        accepted.append(observation)
    write_csv(OUT / 'references_accepted.csv', accepted, REFERENCE_FIELDS)
    write_csv(OUT / 'references_rejected.csv', rejected, REFERENCE_FIELDS+['reasons'])
    position_result = position(residuals)
    labels = CATEGORIES+[OUTSIDE]
    class_result = classification(pairs, labels)
    # stratified() returns copies: transfer accepted evidence by identity before inference.
    for sampled in points+polygons:
        sampled.update({k:v for k,v in identities[sampled['id']].items() if k in ['reference_class','dx_m','dy_m']})
    return {
        'sampling': {'seed': SEED, 'method': 'Acak berstrata kategori, alokasi mendekati seimbang tanpa penggantian.',
            'point_target': 50, 'polygon_target': 100, 'point_count': len(points), 'polygon_count': len(polygons),
            'point_ids': [r['id'] for r in points], 'polygon_ids': [r['id'] for r in polygons],
            'point_strata': {c: sum(r['category'] == c for r in points) for c in CATEGORIES},
            'polygon_strata': {c: sum(r['category'] == c for r in polygons) for c in CATEGORIES},
            'limitation': 'Titik OSM asli adalah kandidat; perlu memastikan lokasi fisik homolog. OA tidak berbobot adalah OA sampel, bukan OA populasi atau area.'},
        'classification': class_result, 'classification_labels': labels, 'position': position_result,
        'coverage_by_category': {
            category: {
                'classification': {'selected': sum(r['category']==category for r in polygons),
                    'accepted': sum(r['category']==category and 'reference_class' in r for r in polygons)},
                'position': {'selected': sum(r['category']==category for r in points),
                    'accepted': sum(r['category']==category and 'dx_m' in r for r in points)},
            } for category in CATEGORIES
        },
        'design_classification': design_estimates(polygons, labels, 'classification'),
        'design_position': design_estimates(points, labels, 'position'),
        'residual_diagnostics': residual_diagnostics(residuals),
        'spatial_autocorrelation': moran(xy, [math.hypot(*r) for r in residuals]),
        'references': {'submitted': len(observations), 'accepted': len(accepted), 'rejected': len(rejected)},
        'accepted_evidence': accepted,
        'residuals': [{'id': r['id'], 'dx_m': r['dx_m'], 'dy_m': r['dy_m'], 'error_m': r['error_m']} for r in records if 'dx_m' in r],
        'status': 'Belum tervalidasi' if not accepted else 'Validasi parsial; cakupan dan asumsi perlu ditinjau',
        'ce90_assumptions': 'CE90 = 1,5175 × RMSE 2D hanya estimasi dengan error normal sirkular tanpa bias. Periksa distribusi, varians sumbu, bias dan P90 empiris sebelum interpretasi.',
    }
