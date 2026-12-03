"""Investigate candidates without equating geometry checks to semantic truth."""
import json
import re
import hashlib
from collections import Counter
from datetime import datetime, timezone
from shapely.geometry import shape, mapping
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree
from .config import REF, OUT, CLEAN, CATEGORIES
from .spatial import TO_UTM
from .evaluate import write_csv

def normalized_name(value):
    return re.sub(r'[^\w]+',' ',value.casefold()).strip()

def audit(records, boundary, quality):
    issues=[]
    for r in records:
        if r['category'] not in CATEGORIES:
            issues.append({'id':r['id'],'rule':'category_domain'})
        if not r['source_url'].endswith(r['id']):
            issues.append({'id':r['id'],'rule':'source_identity'})
        try:
            edited=datetime.fromisoformat(r['osm_timestamp'].replace('Z','+00:00'))
            acquired=datetime.fromisoformat(r['acquired_at'].replace('Z','+00:00'))
            if edited>acquired: issues.append({'id':r['id'],'rule':'timestamp_after_acquisition'})
        except (ValueError,AttributeError,TypeError):
            issues.append({'id':r['id'],'rule':'timestamp_format'})
        if not re.fullmatch(r'(node|way|relation)/[1-9][0-9]*',r['id']):
            issues.append({'id':r['id'],'rule':'identity_format'})
    geometries=[r['projected'] for r in records]
    tree=STRtree(geometries)
    duplicates=[]
    for i,a in enumerate(records):
        for j in tree.query(geometries[i].buffer(100)):
            if j<=i:continue
            b=records[j]
            if a['category']!=b['category']:continue
            distance=geometries[i].distance(geometries[j])
            if distance>100:continue
            same_name=bool(normalized_name(a['name'])) and normalized_name(a['name'])==normalized_name(b['name'])
            node_area=(a['geometry_type']=='Point') != (b['geometry_type']=='Point') and distance==0
            if not same_name and not node_area:continue
            duplicates.append({'id_a':a['id'],'id_b':b['id'],'name_a':a['name'],'name_b':b['name'],
                               'distance_m':distance,'same_normalized_name':same_name,'node_inside_area':node_area,
                               'status':'Perlu penelaahan identitas; tidak dihapus'})
    overlap_rows=[{k:v for k,v in row.items() if k!='geometry'} for row in quality['overlaps']]
    write_csv(OUT/'overlap_investigation.csv',overlap_rows,['id_a','id_b','name_a','name_b','category_a','category_b','area_m2','fraction_a','fraction_b','geometry_relation','same_category','source_a','source_b','status'])
    write_csv(OUT/'duplicate_candidates.csv',duplicates,['id_a','id_b','name_a','name_b','distance_m','same_normalized_name','node_inside_area','status'])
    write_csv(OUT/'attribute_issues.csv',issues,['id','rule'])
    result={'attribute_rules':['category_domain','source_identity','timestamp_format','timestamp_before_acquisition','identity_format'],
            'attribute_issue_count':len(issues),'duplicate_candidates':len(duplicates),
            'overlap_investigated':len(overlap_rows),'overlap_geometry_relations':dict(Counter(r['geometry_relation'] for r in overlap_rows)),
            'overlap_semantically_resolved':0,'decision':'Semua pasangan diperkaya bukti geometri dan sumber; keputusan identitas/izin overlap memerlukan penelaah.'}
    result['boundary']=compare_boundary(records,boundary)
    return result

def compare_boundary(records, boundary):
    path=REF/'big_medan_boundary.geojson'
    manifest=REF/'big_medan_boundary.manifest.json'
    if not path.exists() or not manifest.exists():
        return {'status':'Referensi batas resmi belum tersedia'}
    meta=json.loads(manifest.read_text(encoding='utf-8'))
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta['sha256']:
        raise ValueError('BIG boundary checksum mismatch')
    data=json.loads(path.read_text(encoding='utf-8'))
    if len(data['features'])!=1:raise ValueError('BIG Medan boundary ambiguous')
    f=data['features'][0]
    official=transform(TO_UTM,shape(f['geometry']))
    if not official.is_valid:raise ValueError('BIG boundary invalid; do not repair silently')
    original=transform(TO_UTM,shape(boundary['geometry']))
    outside=[r['id'] for r in records if not official.intersects(r['projected'])]
    intersects=[r['id'] for r in records if official.intersects(r['projected']) and not official.covers(r['projected'])]
    # Separate reference layer; never replace the frozen study population.
    (CLEAN/'boundary_reference.geojson').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    difference={'type':'FeatureCollection','features':[{'type':'Feature','properties':{'role':'Beda batas OSM dan BIG; bukan error posisi fasilitas'},'geometry':mapping(original.symmetric_difference(official))}]}
    from .spatial import TO_WGS
    difference['features'][0]['geometry']=mapping(transform(TO_WGS,original.symmetric_difference(official)))
    (CLEAN/'boundary_difference.geojson').write_text(json.dumps(difference),encoding='utf-8')
    return {'status':'Dibandingkan dengan layanan resmi BIG; tidak merupakan pengesahan hukum batas',
            'source_url':meta['source_url'],'edition':meta.get('edition'),'sha256':meta['sha256'],
            'official_attributes':f['properties'],'osm_area_km2':original.area/1e6,'big_area_km2':official.area/1e6,
            'intersection_over_union':original.intersection(official).area/original.union(official).area,
            'symmetric_difference_km2':original.symmetric_difference(official).area/1e6,
            'hausdorff_m':original.hausdorff_distance(official),'outside_reference_ids':outside,'crossing_reference_ids':intersects,
            'note':'Hausdorff adalah jarak maksimum geometris antarbatas, bukan RMSE/CE90 fasilitas. Snapshot 921 objek tetap dipertahankan.'}
