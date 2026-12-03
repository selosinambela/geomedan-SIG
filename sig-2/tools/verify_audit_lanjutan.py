"""Verify original checksums, source hashes, row counts and additional outputs."""
import csv, json, hashlib, math
from pathlib import Path
from pipeline.config import ROOT, OUT, REF
import fiona

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
    d=OUT/'audit_lanjutan';s=read(d/'ringkasan.json');old=read(OUT/'checksums.json')
    assert all(digest(ROOT/name)==h for name,h in old.items())
    c=rows(d/'klasifikasi_104.csv');p=rows(d/'posisi_rel_50.csv');full=rows(d/'posisi_rel_semua.csv');a=rows(d/'titik_terhadap_area.csv')
    assert len(c)==len({r['npsn'] for r in c})==104
    assert len(p)==len({r['id'] for r in p})==50 and len(full)==61
    for r in c:assert digest(REF/r['ref_file'])==r['ref_sha256']
    for r in full:
        for prefix in ['bkad','pemko']:assert digest(REF/r[prefix+'_file'])==r[prefix+'_sha256']
    for r in a:assert digest(REF/r['source_file'])==r['source_sha256']
    assert sum(r['correct']=='True' for r in c)==102
    assert abs(sum(r['correct']=='True' for r in c)/len(c)-s['classification']['oa'])<1e-12
    assert abs(math.sqrt(sum(float(r['distance_m'])**2 for r in p)/len(p))-s['position_relative']['rmse_2d'])<1e-8
    assert s['position_relative']['ce90_absolute'] is None
    gpkg=ROOT/'qgis/audit-lanjutan.gpkg'
    assert set(fiona.listlayers(gpkg))==set(s['layers'])
    for k,n in s['layers'].items():
        with fiona.open(gpkg,layer=k) as layer:assert len(layer)==n and layer.crs.to_epsg()==32647
    paths=list(d.glob('*'))+[gpkg,OUT/'laporan_lengkap.pdf',ROOT/'assets/audit-lanjutan.js']
    paths=[p for p in paths if p.is_file() and p.name!='checksums.json']
    (d/'checksums.json').write_text(json.dumps({p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'PASS','original_checksums':len(old),'polygons':104,'label_matches':102,'relative_point_pairs':50,'pair_frame':61,'area_comparisons':len(a),'gpkg_layers':s['layers'],'absolute_position_status':'not validated'},indent=2))
if __name__=='__main__':main()
