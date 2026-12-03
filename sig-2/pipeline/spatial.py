"""Geometry assembly and QA; Shapely/GEOS, always retain source coordinates."""
import hashlib
import json
from collections import Counter
from shapely import make_valid, to_wkb
from shapely.geometry import Point, LineString, Polygon, MultiPolygon, mapping
from shapely.ops import linemerge, unary_union, transform
from shapely.strtree import STRtree
from pyproj import Transformer
from .config import CATEGORIES, THRESHOLDS, classify

TO_UTM = Transformer.from_crs(4326, 32647, always_xy=True).transform
TO_WGS = Transformer.from_crs(32647, 4326, always_xy=True).transform

def rings_from_members(members, role):
    lines = []
    for member in members:
        if member.get('role', '') != role:
            continue
        if member.get('type') != 'way' or not member.get('geometry'):
            raise ValueError('Nested or missing relation member; not silently approximated')
        coords = [(p['lon'], p['lat']) for p in member['geometry'] if p is not None]
        if len(coords) != len(member['geometry']) or len(coords) < 2:
            raise ValueError('Incomplete relation member')
        lines.append(LineString(coords))
    if not lines:
        return []
    merged = linemerge(lines)
    rings = [merged] if merged.geom_type == 'LineString' else list(merged.geoms)
    if any(not ring.is_closed for ring in rings):
        raise ValueError('Unclosed relation rings')
    return [Polygon(ring.coords) for ring in rings]

def osm_geometry(element):
    if element['type'] == 'node':
        return Point(element['lon'], element['lat'])
    if element['type'] == 'way':
        coords = [(p['lon'], p['lat']) for p in element.get('geometry', []) if p is not None]
        if len(coords) < 2:
            raise ValueError('Missing way geometry')
        # area=no overrides a closed ring; linear platforms stay linework.
        if len(coords) >= 4 and coords[0] == coords[-1] and element.get('tags', {}).get('area') != 'no':
            return Polygon(coords)
        return LineString(coords)
    if element.get('tags', {}).get('type') not in ['multipolygon', 'boundary']:
        raise ValueError('Non-area relation (route/site) is not a polygon')
    members = [dict(m, role=m.get('role') or 'outer') for m in element.get('members', []) if m.get('role') in ['', 'outer', 'inner']]
    outer = rings_from_members(members, 'outer')
    if not outer:
        raise ValueError('No outer rings')
    inner = rings_from_members(members, 'inner')
    holes = [[] for _ in outer]
    for ring in inner:
        containers = [i for i, shell in enumerate(outer) if shell.covers(ring)]
        if not containers:
            raise ValueError('Inner ring outside all outer shells')
        owner = min(containers, key=lambda i: outer[i].area)
        holes[owner].append(list(ring.exterior.coords))
    parts = [Polygon(shell.exterior.coords, holes[i]) for i, shell in enumerate(outer)]
    return MultiPolygon(parts) if len(parts) > 1 else parts[0]

def extract_dimension(geometry, dimension):
    valid_types = {'point': ['Point', 'MultiPoint'], 'polygon': ['Polygon', 'MultiPolygon'], 'line': ['LineString', 'MultiLineString']}[dimension]
    if geometry.geom_type in valid_types:
        return geometry
    parts = [g for g in getattr(geometry, 'geoms', []) if g.geom_type in valid_types]
    return unary_union(parts) if parts else None

def clean(boundary_raw, raw, manifest):
    rels = [e for e in boundary_raw['elements'] if e['type'] == 'relation' and e.get('tags', {}).get('name') in ['Medan', 'Kota Medan']]
    if len(rels) != 1:
        raise ValueError('Administrative boundary ambiguous')
    rel = rels[0]
    boundary = osm_geometry(rel)
    if not boundary.is_valid or boundary.area <= 0:
        raise ValueError('Administrative boundary must be valid before clipping')
    boundary_utm = transform(TO_UTM, boundary)
    records, excluded, history, seen = [], [], [], set()
    raw_invalid = 0
    assembled_relations = {}
    for element in sorted(raw['elements'], key=lambda e: (e['type'] != 'relation', e['type'], e['id'])):
        oid = f'{element["type"]}/{element["id"]}'
        tags = element.get('tags', {})
        matches = classify(tags)
        if not matches:
            excluded.append({'id': oid, 'reason': 'No category matched'})
            continue
        if oid in seen:
            excluded.append({'id': oid, 'reason': 'Duplicate OSM identity'})
            continue
        seen.add(oid)
        if oid in assembled_relations and assembled_relations[oid]['category'] == matches[0]:
            excluded.append({'id': oid, 'reason': 'Tagged outer member of accepted multipolygon', 'represented_by': assembled_relations[oid]['id']})
            continue
        try:
            original = osm_geometry(element)
            dimensional_type = 'polygon' if original.geom_type in ['Polygon', 'MultiPolygon'] else 'point' if original.geom_type == 'Point' else 'line'
            original_valid = original.is_valid
            projected = transform(TO_UTM, original)
            steps = ['Assemble original OSM geometry', 'Reproject EPSG:4326 to EPSG:32647']
            if not original_valid:
                raw_invalid += 1
                projected = extract_dimension(make_valid(projected), dimensional_type)
                steps.append('GEOS make_valid; inspect repaired object')
                if projected is None:
                    raise ValueError('Repair collapsed geometry')
            if not projected.intersects(boundary_utm):
                excluded.append({'id': oid, 'reason': 'Outside administrative polygon'})
                continue
            clipped = not boundary_utm.covers(projected)
            clipped_geometry = extract_dimension(projected.intersection(boundary_utm), dimensional_type) if clipped else projected
            if clipped_geometry is None or clipped_geometry.is_empty:
                excluded.append({'id': oid, 'reason': 'No geometry of original dimension after clip'})
                continue
            if not clipped_geometry.is_valid:
                raise ValueError('Invalid geometry after clipping')
            if clipped:
                steps.append('Clip to administrative boundary')
            # Preserve raw coordinates for unchanged geometries; projected geometry is only for calculations.
            display = transform(TO_WGS, clipped_geometry) if clipped or not original_valid else original
            item = {'id': oid, 'category': matches[0], 'category_matches': matches, 'name': tags.get('name', ''),
                    'geometry_type': display.geom_type, 'osm_type': element['type'], 'tags': tags,
                    'osm_version': element.get('version'), 'osm_timestamp': element.get('timestamp'),
                    'source_url': 'https://www.openstreetmap.org/'+oid, 'acquired_at': manifest['acquired_at'],
                    'license': 'ODbL-1.0', 'crs': 'EPSG:4326', 'analysis_crs': 'EPSG:32647',
                    'clipped': clipped, 'repaired': not original_valid, 'category_conflict': len(matches) > 1,
                    'area_m2': clipped_geometry.area if dimensional_type == 'polygon' else None,
                    'validation_status': 'Belum tervalidasi', 'geometry': display, 'projected': clipped_geometry,
                    'history': steps}
            records.append(item)
            history.append({'id': oid, 'steps': steps, 'original_valid': original_valid, 'original_type': original.geom_type, 'output_type': display.geom_type})
            if element['type'] == 'relation':
                for member in element.get('members', []):
                    if member.get('type') == 'way' and member.get('role', '') in ['', 'outer']:
                        assembled_relations['way/'+str(member['ref'])] = {'category': matches[0], 'id': oid}
        except Exception as exc:
            excluded.append({'id': oid, 'reason': str(exc)})
    if not records:
        raise ValueError('No accepted facilities')
    boundary_feature = {'type': 'Feature', 'id': 'relation/'+str(rel['id']), 'properties': {
        'name': rel['tags']['name'], 'admin_level': rel['tags'].get('admin_level'),
        'source_url': 'https://www.openstreetmap.org/relation/'+str(rel['id']), 'tags': rel['tags'],
        'license': 'ODbL-1.0', 'area_km2': boundary_utm.area/1e6,
        'authority_status': 'Batas administratif OSM, belum disahkan terhadap batas resmi Pemko/BIG'}, 'geometry': mapping(boundary)}
    return records, boundary_feature, excluded, history, raw_invalid

def feature(record):
    return {'type': 'Feature', 'id': record['id'], 'properties': {k: v for k, v in record.items() if k not in ['geometry', 'projected']}, 'geometry': mapping(record['geometry'])}

def topology(records):
    polygons = [r for r in records if r['geometry_type'] in ['Polygon', 'MultiPolygon']]
    geoms = [r['projected'] for r in polygons]
    tree = STRtree(geoms)
    overlaps, duplicates, slivers = [], [], []
    for i, record in enumerate(polygons):
        geom = geoms[i]
        if geom.area < THRESHOLDS['sliver_screen_m2']:
            slivers.append({'id': record['id'], 'area_m2': geom.area, 'status': 'review_required'})
        for j in tree.query(geom, predicate='intersects'):
            if j <= i:
                continue
            other = polygons[j]
            if geom.equals(geoms[j]):
                duplicates.append({'id_a': record['id'], 'id_b': other['id'], 'same_category': record['category'] == other['category']})
            intersection = geom.intersection(geoms[j])
            if intersection.area > THRESHOLDS['overlap_screen_m2']:
                intersection = extract_dimension(intersection, 'polygon')
                overlaps.append({'id_a': record['id'], 'id_b': other['id'], 'area_m2': intersection.area,
                    'name_a':record['name'], 'name_b':other['name'],
                    'category_a':record['category'], 'category_b':other['category'],
                    'fraction_a':intersection.area/geom.area, 'fraction_b':intersection.area/geoms[j].area,
                    'geometry_relation':'containment' if geom.covers(geoms[j]) or geoms[j].covers(geom) else 'partial_overlap',
                    'source_a':record['source_url'], 'source_b':other['source_url'],
                    'same_category': record['category'] == other['category'], 'status': 'review_required',
                    'geometry': mapping(transform(TO_WGS, intersection))})
    point_groups = {}
    for record in records:
        digest = hashlib.sha256(to_wkb(record['projected'].normalize())).hexdigest()
        point_groups.setdefault((record['category'], digest), []).append(record['id'])
    exact_groups = [ids for ids in point_groups.values() if len(ids) > 1]
    return {'invalid_clean': sum(not r['projected'].is_valid for r in records), 'polygon_count': len(polygons),
            'overlap_candidates': len(overlaps), 'same_category_overlaps': sum(x['same_category'] for x in overlaps),
            'sliver_candidates': len(slivers), 'duplicate_geometry_groups': len(exact_groups), 'duplicate_groups': exact_groups,
            'gap_count': None, 'gap_status': 'Tidak berlaku: fasilitas diskret bukan layer penutup wilayah; ruang antar fasilitas bukan error gap.',
            'rule': 'Overlap >1 m² dan poligon <1 m² adalah kandidat pemeriksaan, bukan otomatis kesalahan. Fasilitas dapat berada dalam kampus/kompleks yang sama.',
            'overlaps': overlaps, 'slivers': slivers, 'polygon_duplicates': duplicates}

def completeness(records):
    # Source attributes, rather than mandatory values generated by the pipeline.
    named = sum(bool(r['tags'].get('name', '').strip()) for r in records)
    themed = sum(bool(classify(r['tags'])) for r in records)
    fields = [('name','Nama',True,lambda t:bool(t.get('name','').strip())),
              ('category_tag','Tag kategori',True,lambda t:bool(classify(t))),
              ('street','Alamat jalan',False,lambda t:bool(t.get('addr:street','').strip())),
              ('operator','Pengelola',False,lambda t:bool(t.get('operator','').strip())),
              ('access','Akses',False,lambda t:bool(t.get('access','').strip())),
              ('contact','Telepon atau website',False,lambda t:any(t.get(k,'').strip() for k in ['phone','contact:phone','website','contact:website']))]
    attributes=[]
    for key,label,required,predicate in fields:
        count=sum(predicate(r['tags']) for r in records)
        attributes.append({'key':key,'label':label,'required':required,'filled':count,'total':len(records),
                           'ratio_pct':100*count/len(records),'status':('Memenuhi' if 100*count/len(records)>=95 else 'Belum memenuhi') if required else 'Deskriptif; bukan syarat wajib'})
    return {'required_source_attributes': ['name', 'minimal satu tag kategori sesuai kamus'],
            'attributes':attributes, 'name_ratio_pct':100*named/len(records),
            'decision':'Belum memenuhi per atribut wajib' if named/len(records)<.95 else 'Memenuhi atribut wajib',
            'filled': named+themed, 'expected': 2*len(records), 'ratio_pct': 100*(named+themed)/(2*len(records)),
            'name_filled': named, 'name_missing': len(records)-named, 'category_tag_filled': themed,
            'note': 'Kelengkapan atribut sumber, bukan kelengkapan inventaris fasilitas Kota Medan. Tag kategori lengkap karena filter akuisisi.',
            'by_category': {c: {'total': sum(r['category'] == c for r in records), 'named': sum(r['category'] == c and bool(r['name'].strip()) for r in records)} for c in CATEGORIES}}
