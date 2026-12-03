"""Inspect public original shapefiles and produce reproducible identity evidence."""
import json, csv
from pathlib import Path
from collections import Counter
from osgeo import ogr
ogr.UseExceptions()
from shapely.geometry import shape, mapping, Point
from shapely.ops import transform
from shapely.strtree import STRtree
from pipeline.spatial import TO_UTM
from pipeline.bulk_sources import BULK, ROOT
from scripts.match_bulk_references import norm
from difflib import SequenceMatcher

result={}
for layer in ['PENDIDIKAN_PT_50K','RTH_KOTA_MEDAN_AR']:
    path=BULK/f'geoportal_{layer}.zip'
    ds=ogr.Open('/vsizip/'+path.as_posix())
    if ds is None:raise ValueError('Cannot read original reference shapefile')
    ly=ds.GetLayer(0)
    features=[json.loads(f.ExportToJson()) for f in ly]
    source=ly.GetSpatialRef()
    if not source.IsGeographic() or source.GetAuthorityCode(None)!='4326':raise ValueError('Inspect reference CRS before use')
    # WFS 2.0 shape-zip uses EPSG:4326 authority axis order (latitude, longitude).
    # Verified against the provider's GeoJSON coordinates and explicit CRS axes.
    for f in features:
        g=shape(f['geometry'])
        if not (0<g.bounds[0]<10 and 96<g.bounds[1]<102):raise ValueError('Unexpected WFS axis order')
        f['geometry']=mapping(transform(lambda x,y:(y,x),g))
    out={'type':'FeatureCollection','features':features}
    (BULK/f'{layer}_original_precision.geojson').write_text(json.dumps(out,ensure_ascii=True),encoding='utf-8')
    result[layer]={'features':len(features),'crs':source.ExportToWkt(),'processing':'EPSG authority lat/lon axes swapped to GeoJSON lon/lat; original ZIP retained; no rounding or geometry repair','invalid_geometry':sum(not shape(f['geometry']).is_valid for f in features),
                   'types':dict(Counter(f['geometry']['type'] for f in features)),
                   'classes':dict(Counter(f['properties'].get('NAMOBJ') for f in features)) if layer.startswith('RTH') else None,
                   'position_eligible':False,'reason':'No survey date/accuracy/physical point definition; education layer designated 50K. Publication 2025-01-01 is not survey date.'}
    print(layer,json.dumps(result[layer],ensure_ascii=True))
(BULK/'geometry_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
osm=json.loads((ROOT/'data/clean/facilities.geojson').read_text(encoding='utf-8'))['features']
refs=json.loads((BULK/'reference_index.json').read_text(encoding='utf-8'))
school=json.loads((BULK/'PENDIDIKAN_PT_50K_original_precision.geojson').read_text(encoding='utf-8'))['features']
for f in school:
    coords=f['geometry']['coordinates']
    if not (96<coords[0]<102 and 0<coords[1]<10):continue
    refs.append({'ref_id':'BKAD:'+str(f['id']),'name':f['properties']['NAMOBJ'].encode('utf-8',errors='replace').decode('utf-8'),'address':str(f['properties'].get('REMARK','')).encode('utf-8',errors='replace').decode('utf-8'),
                 'category':'Pendidikan','lon':coords[0],'lat':coords[1],'source_file':'bulk/geoportal_PENDIDIKAN_PT_50K.zip','metadata_year':'2025 publication'})
for r in refs:
    r['_name']=norm(r['name'])
    if 'lon' in r:r['_geom']=transform(TO_UTM,Point(r['lon'],r['lat']))
matches=[]
for f in osm:
    p=f['properties'];g=transform(TO_UTM,shape(f['geometry'])); n=norm(p['name'])
    for r in refs:
        if '_geom' not in r:continue
        distance=g.distance(r['_geom'])
        if distance>150:continue
        score=SequenceMatcher(None,n,r['_name']).ratio() if n else 0
        matches.append({'osm_id':p['id'],'osm_name':p['name'],'osm_category':p['category'],'sample_classification':p['sample_classification'],'sample_position':p['sample_position'],
                        'reference_id':r['ref_id'],'reference_name':r['name'],'reference_address':r.get('address'),'reference_category':r['category'],
                        'distance_to_geometry_m':round(distance,3),'name_similarity':round(score,3),'source_file':r['source_file'],
                        'metadata_year':r.get('metadata_year'),'status':'Identity candidate only; distance is not a homologous positional residual'})
with (BULK/'spatial_candidates.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    w=csv.DictWriter(stream,fieldnames=list(matches[0]));w.writeheader();w.writerows(matches)
print('Spatial candidate pairs',len(matches))

rth=json.loads((BULK/'RTH_KOTA_MEDAN_AR_original_precision.geojson').read_text(encoding='utf-8'))['features']
rth_geoms=[transform(TO_UTM,shape(f['geometry'])) for f in rth]
rth_tree=STRtree(rth_geoms)
rth_matches=[]
for f in osm:
    p=f['properties']
    if p['category']!='Ruang Terbuka' or not p['sample_classification']:continue
    geom=transform(TO_UTM,shape(f['geometry']))
    for idx in rth_tree.query(geom,predicate='intersects'):
        area=geom.intersection(rth_geoms[idx]).area
        if area<=1:continue
        rth_matches.append({'osm_id':p['id'],'osm_name':p['name'],'rth_id':rth[idx]['id'],
                            'rth_class':rth[idx]['properties']['NAMOBJ'],'overlap_m2':round(area,3),
                            'fraction_of_osm':round(area/geom.area,6),
                            'decision':'Candidate only: RTH categories may describe planning designation; overlap does not establish current use or matching boundaries'})
with (BULK/'rth_sample_candidates.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    fields=['osm_id','osm_name','rth_id','rth_class','overlap_m2','fraction_of_osm','decision']
    w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(rth_matches)
print('RTH sample pairs',len(rth_matches),'unique OSM sample IDs',len({r['osm_id'] for r in rth_matches}))
