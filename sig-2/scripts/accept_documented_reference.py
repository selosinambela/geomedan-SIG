"""Record one explicitly reviewed thematic match; never copy portal coordinates into RMSE."""
import csv
import hashlib
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pipeline.config import REF

def main():
    # Reviewed evidence: exact name, street/number, postcode and website; active
    # registry, operating document upload on 20 May 2026. Not a field observation.
    from pipeline.evaluate import REFERENCE_FIELDS, write_csv
    evidence=REF/'santo_thomas_detail.html'
    content=evidence.read_text(encoding='utf-8')
    for expected in ['10211008','SMP SWASTA SANTO THOMAS 1 MEDAN','Parman No. 109','20112','20 Mei 2026','Aktif']:
        if expected not in content:raise ValueError('Reviewed source changed: '+expected)
    with (REF/'observations.csv').open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
    if any(r['id']=='way/1026671819' and r['kind']=='classification' for r in rows):
        print('Existing observation retained; never overwrite reviewer decision.');return
    rows.append(dict.fromkeys(REFERENCE_FIELDS,'')|{
        'kind':'classification','id':'way/1026671819','reference_class':'Pendidikan',
        'source_url':'https://referensi.data.kemendikdasmen.go.id/satpen/detail/10211008',
        'source_date':'2026-05-20','source_date_role':'Operating-document upload date shown by registry; not survey date',
        'independent':'yes','temporal_match':'yes','reviewer':'Codex: document-based thematic review; not field survey',
        'decision':'accepted','evidence_file':evidence.name,'evidence_sha256':hashlib.sha256(evidence.read_bytes()).hexdigest(),
        'evidence_kind':'official_document',
        'notes':'Reference class derived from official Bentuk Pendidikan=SMP, NPSN 10211008. Exact OSM name, Jl S. Parman No 109, postcode 20112 and school website agree with registry. Registry shows active status, no operating end date, document uploaded 20 May 2026; reviewed 3 Dec 2026 for snapshot 2 Dec. This supports thematic identity only; actual footprint, positional accuracy and measurement date remain unverified. Portal coordinates are not used as position truth.'})
    write_csv(REF/'observations.csv',rows,REFERENCE_FIELDS)
    print('Recorded 1 reviewed thematic reference; 0 positional references.')

if __name__=='__main__':main()
