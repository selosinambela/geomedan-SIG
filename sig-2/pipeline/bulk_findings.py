"""Keep bulk evidence, enrichment and unresolved quality issues separate from raw OSM."""
import csv,hashlib,json
from .config import REF,OUT,CLEAN
from .evaluate import write_csv

def load_bulk(records, accepted_evidence):
    folder=REF/'bulk'
    path=folder/'screening_summary.json'
    if not path.exists() or not (REF/'bulk_review_decisions.json').exists():return None
    screening=json.loads(path.read_text(encoding='utf-8'))
    packet=json.loads((REF/'bulk_review_decisions.json').read_text(encoding='utf-8'))
    by_id={r['id']:r for r in records}
    corrections=[]
    accepted={(r['id'],r['evidence_sha256']) for r in accepted_evidence if r['kind']=='classification'}
    for decision in packet['decisions']:
        if (decision['id'],decision['evidence_sha256']) not in accepted:continue
        evidence=REF/decision['evidence_file']
        if hashlib.sha256(evidence.read_bytes()).hexdigest()!=decision['evidence_sha256']:raise ValueError('Reviewed bulk evidence changed')
        record=by_id[decision['id']]
        for key in ['verified_name','verified_address']:
            if not decision.get(key):continue
            before=record.get(key,'')
            record[key]=decision[key]
            corrections.append({'id':record['id'],'field':key,'before':before,'after':decision[key],
                'original_osm_name':record['name'],'source_file':decision['evidence_file'],'source_sha256':decision['evidence_sha256'],
                'source_url':decision['source_url'],'source_date':decision['source_date'],'source_date_role':decision['source_date_role'],
                'reviewer':decision['reviewer'],'action':'Derived enrichment only; raw OSM name/tags/geometry retained'})
        record['history'].append('Append reviewed institutional name/address as separate verified fields; original OSM attributes retained')
    write_csv(OUT/'attribute_enrichment_history.csv',corrections,list(corrections[0]) if corrections else ['id','field','before','after'])
    geometry=json.loads((folder/'geometry_audit.json').read_text(encoding='utf-8'))
    for src,dest in [('PENDIDIKAN_PT_50K','reference_education'),('RTH_KOTA_MEDAN_AR','reference_rth')]:
        data=json.loads((folder/(src+'_original_precision.geojson')).read_text(encoding='utf-8'))
        for f in data['features']:
            for key,value in list(f['properties'].items()):
                if isinstance(value,str):
                    decoded=value.encode('utf-8',errors='replace').decode('utf-8')
                    if decoded!=value:f['properties']['text_encoding_note']='Undecodable source bytes displayed as ?; original ZIP retained'
                    f['properties'][key]=decoded
            f['properties']['evidence_role']='Reference candidate; not accepted positional truth'
            f['properties']['publication_date']='2025-01-01'
        # Escape original undecodable shapefile name bytes; raw ZIP remains the authority.
        (CLEAN/(dest+'.geojson')).write_text(json.dumps(data,ensure_ascii=True),encoding='utf-8')
    manifests=[json.loads(p.read_text(encoding='utf-8')) for p in folder.glob('*.manifest.json')]
    for m in manifests:
        if m.get('sha256') and hashlib.sha256((folder/m['file']).read_bytes()).hexdigest()!=m['sha256']:raise ValueError('Bulk acquisition checksum mismatch '+m['file'])
    write_csv(OUT/'bulk_acquisition_manifest.csv',manifests,['file','source_url','acquired_at','status','bytes','sha256','error'])
    rth_candidates=folder/'rth_sample_candidates.csv'
    rth_samples=0
    if rth_candidates.exists():
        with rth_candidates.open(encoding='utf-8-sig',newline='') as stream:
            rth_samples=len({row['osm_id'] for row in csv.DictReader(stream)})
        (OUT/'rth_sample_candidates.csv').write_bytes(rth_candidates.read_bytes())
    return {'catalog_datasets':len(json.loads((folder/'medanterkini_datasets.json').read_text(encoding='utf-8'))['data']),
            'catalog_resources':len(json.loads((folder/'medanterkini_resources.json').read_text(encoding='utf-8'))['data']),
            'screening':screening,'geometry':geometry,'reviewed_new_labels':sum((r['id'],r['evidence_sha256']) in accepted for r in packet['decisions']),
            'enriched_objects':len({r['id'] for r in corrections}),'enriched_fields':len(corrections),
            'rth_samples_with_intersection':rth_samples,
            'unresolved_discrepancies':packet['discrepancies'],
            'position_accepted':0,
            'limitation':'Institutional document labels do not validate footprint, current licence or surveyed position. Bulk coordinates have no documented accuracy/homology; no position score is calculated.',
            'scope_decision':'Keep four categories and existing sample. Education-only research would need a revised question, new sampling frame/allocation and explicit approval; it would not fix missing positional truth.'}

def review_pairs(summary):
    """Annotate every candidate pair with independent matches, without forced decisions."""
    source=REF/'bulk'/'spatial_candidates.csv'
    if not source.exists():return
    with source.open(encoding='utf-8-sig',newline='') as f:matches=list(csv.DictReader(f))
    (OUT/'bulk_spatial_candidates.csv').write_bytes(source.read_bytes())
    by_id={}
    for row in matches:
        if row['osm_category']==row['reference_category'] and float(row['name_similarity'])>=.65:
            by_id.setdefault(row['osm_id'],[]).append(row['reference_id'])
    rows=[]
    for kind,file in [('overlap','overlap_investigation.csv'),('duplicate','duplicate_candidates.csv')]:
        with (OUT/file).open(encoding='utf-8-sig',newline='') as stream:
            for row in csv.DictReader(stream):
                a,b=by_id.get(row['id_a'],[]),by_id.get(row['id_b'],[])
                rows.append({'kind':kind,'id_a':row['id_a'],'id_b':row['id_b'],'name_a':row.get('name_a',''),'name_b':row.get('name_b',''),
                             'reference_candidates_a':'; '.join(a),'reference_candidates_b':'; '.join(b),
                             'same_reference_candidates':'; '.join(sorted(set(a)&set(b))),
                             'status':'Review required: a shared institution can legitimately have separate buildings; different names can be departments in one campus. Do not auto-delete.',
                             'geometry_relation':row.get('geometry_relation',''),'area_m2':row.get('area_m2','')})
    write_csv(OUT/'pair_evidence_review.csv',rows,list(rows[0]))
    summary['pair_review']={'overlap_pairs':sum(r['kind']=='overlap' for r in rows),'duplicate_pairs':sum(r['kind']=='duplicate' for r in rows),
                          'pairs_with_reference_candidates':sum(bool(r['reference_candidates_a'] or r['reference_candidates_b']) for r in rows),
                          'confirmed_deletions':0,'rule':'Independent candidate links are evidence for review, not automatic duplicate or topology decisions.'}
    (OUT/'bulk_reference_audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
