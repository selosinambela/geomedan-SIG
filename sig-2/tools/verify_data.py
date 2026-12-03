"""Verify actual data lineage and reopened QGIS products, not just file existence."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from shapely.geometry import shape
from shapely.ops import transform
from qgis.core import QgsApplication, QgsProject
from pipeline.config import ROOT, RAW, CLEAN, OUT
from pipeline.spatial import TO_UTM
from pipeline.metrics import classification, position

def main():
    summary=json.loads((OUT/'summary.json').read_text(encoding='utf-8'))
    features=json.loads((CLEAN/'facilities.geojson').read_text(encoding='utf-8'))['features']
    raw=json.loads((RAW/'facilities_osm.json').read_text(encoding='utf-8'))['elements']
    by_id={f"{e['type']}/{e['id']}":e for e in raw}
    ids=[f['id'] for f in features]
    assert len(ids)==len(set(ids))==summary['counts']['total']
    frozen=json.loads((RAW/'study_population.json').read_text(encoding='utf-8'))
    assert {f['id']:hashlib.sha256(json.dumps(f['geometry'],sort_keys=True,separators=(',',':')).encode()).hexdigest() for f in features}==frozen['geometry_sha256_by_id']
    assert Counter(f['properties']['category'] for f in features)==summary['counts']['categories']
    bound=transform(TO_UTM,shape(json.loads((CLEAN/'boundary.geojson').read_text(encoding='utf-8'))['features'][0]['geometry']))
    for f in features:
        assert f['id'] in by_id
        assert f['properties']['tags']==by_id[f['id']]['tags']
        geometry=shape(f['geometry'])
        assert geometry.is_valid and not geometry.is_empty
        assert bound.buffer(.001).covers(transform(TO_UTM,geometry)), f['id']
        if f['geometry']['type']=='Point':
            source=by_id[f['id']]
            assert f['geometry']['coordinates']==[source['lon'],source['lat']]
    for kind,target in [('points',50),('polygons',100)]:
        sample=json.loads((CLEAN/f'sample_{kind}.geojson').read_text(encoding='utf-8'))['features']
        assert len(sample)==target
        assert len({f['id'] for f in sample})==target
        assert all(f['id'] in ids for f in sample)
    samples=list(csv.DictReader((OUT/'samples.csv').open(encoding='utf-8-sig')))
    assert len(samples)==150
    accepted=list(csv.DictReader((OUT/'references_accepted.csv').open(encoding='utf-8-sig')))
    assert len(accepted)==summary['evaluation']['references']['accepted']
    # Independent recomputation from accepted evidence exported into actual features.
    pairs=[(f['properties']['reference_class'],f['properties']['category']) for f in features if 'reference_class' in f['properties']]
    from pipeline.config import CATEGORIES
    assert classification(pairs,summary['evaluation']['classification_labels'])==summary['evaluation']['classification']
    residuals=[(f['properties']['dx_m'],f['properties']['dy_m']) for f in features if 'dx_m' in f['properties']]
    assert position(residuals)==summary['evaluation']['position']
    app=QgsApplication([],False);app.initQgis()
    project=QgsProject.instance()
    assert project.read(str(ROOT/'qgis/GeoMedan-SIG-2.qgz'))
    reopened={}
    for layer in project.mapLayers().values():
        assert layer.isValid(), layer.name()
        assert layer.crs().authid()=='EPSG:32647'
        key=layer.source().split('layername=')[-1]
        reopened[key]=layer.featureCount()
        assert reopened[key]==summary['qgis']['layers'][key]
        for feature in layer.getFeatures():
            assert feature.geometry().isGeosValid(), (key,feature.id())
    assert reopened==summary['qgis']['layers']
    for relative,checksum in json.loads((OUT/'checksums.json').read_text()).items():
        assert hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()==checksum, relative
    result={'status':'PASS','actual_objects':len(features),'samples':len(samples),'qgis_layers_reopened':reopened,
            'accepted_references':len(accepted),'checks':['source identity and original tags','validity and exact boundary clip','original point coordinates','sample uniqueness','metric recomputation','QGIS reopen / CRS / counts / valid geometries','output SHA-256']}
    (ROOT/'.qa').mkdir(exist_ok=True)
    (ROOT/'.qa/data-validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
