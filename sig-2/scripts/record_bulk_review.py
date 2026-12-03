"""Record explicit document review decisions after bulk matching; never accept similarity alone."""
import csv, json, hashlib
from html.parser import HTMLParser
from pipeline.bulk_sources import ROOT,BULK

class Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,value):
        if value.strip():self.parts.append(value.strip())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ref=ROOT/'data/references'
    # Explicitly reviewed identities: same numbered name, official address and local
    # bulk location. Distances locate institutions only, never homologous survey points.
    schools=[
        ('way/1040541158','10210995','SMP NEGERI 45','Jl. Jala Raya Griya Martubung','BKAD:2'),
        ('way/1040556927','10210944','SMP NEGERI 25','Jl. Rawe II No. 10','BKAD:16'),
        ('way/1040760659','10209911','SD NEGERI 060799','Jln Jala Raya Blok X Griya Martubung','01jxv8z59t4qct9n911e9w81yw:xl/worksheets/sheet1.xml:14'),
        ('way/1455701764','10210148','SD NEGERI 067265','Jl. Batang Kilat','BKAD:11'),
        ('way/1455767185','10209831','SD NEGERI 060953','Jl. Pancing IV','BKAD:6'),
        ('way/1455930330','10209793','SD NEGERI 064009','Jl.Kapt. Rahmad Buddin','BKAD:36'),
        ('way/1456025639','10220846','SD NEGERI 067261','Jl. Sehat Komplek Panggon Indah','BKAD:39'),
    ]
    hospitals=[
        ('way/631695399',18,'RSU Muhammadiyah','01jz9k4182k35y0k8pye2qq7tc:xl/worksheets/sheet1.xml:30'),
        ('way/782914980',47,'RSU Royal Prima','OSM address matches Ayahanda 68A; bulk spatial corroboration 10.106 m'),
        ('way/782970770',29,'RSU Elisabeth','OSM addr:full matches Jalan H. Misbah No.7; distinct name and city'),
        ('way/962091719',12,'RSU Royal Maternity','01jz9k4182k35y0k8pye2qq7tc:xl/worksheets/sheet1.xml:54'),
        ('way/962164958',45,'RSU Materna','01jz9k4182k35y0k8pye2qq7tc:xl/worksheets/sheet1.xml:47'),
        ('way/1044794043',32,'RSU ESHMUN','01jz9k4182k35y0k8pye2qq7tc:xl/worksheets/sheet1.xml:66; old address Tanah 600 differs in granularity from current Marelan Raya, so address enrichment withheld'),
    ]
    with (ref/'observations.csv').open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); fields=reader.fieldnames; observations=list(reader)
    decisions=[]
    common={'kind':'classification','independent':'yes','temporal_match':'yes','decision':'accepted',
            'reviewer':'Codex: explicit document-based thematic review, 2026-12-03; no field survey',
            'evidence_kind':'official_document'}
    for oid,npsn,expected,address,location in schools:
        path=BULK/f'school_current_{npsn}.html'
        parser=Text();parser.feed(path.read_text(encoding='utf-8'));t=parser.parts
        for value in [npsn+' ↗','Status Satuan Pendidikan ODS','Indikator Keaktifan ODS','Alamat']:
            if value not in t:raise ValueError('Missing reviewed field '+value)
        if t[t.index('Status Satuan Pendidikan ODS')+1]!='Aktif':raise ValueError('Registry no longer active')
        name=t[t.index('Nama')+1]
        if expected not in name or address!=t[t.index('Alamat')+1]:raise ValueError('Reviewed identity changed')
        meta=json.loads(path.with_name(path.name+'.manifest.json').read_text(encoding='utf-8'))
        decisions.append(common|{'id':oid,'reference_class':'Pendidikan','source_url':meta['source_url'],'source_date':meta['acquired_at'][:10],
            'source_date_role':'Snapshot of explicitly active official registry state; not field observation or SK upload date',
            'evidence_file':path.relative_to(ref).as_posix(),'evidence_sha256':digest(path),
            'notes':f'Class based on official SD/SMP type and explicit active ODS state captured 3 Dec 2026, one day after OSM snapshot. Exact numbered school name and address agree with bulk identity {location}; old bulk geometry is used only to locate the institution. Current registry state supports institutional class, not surveyed footprint or guaranteed same-day field operation. Historical source dates and registry lag remain limitations.',
            'verified_name':name,'verified_address':address,'corroborating_reference':location})
    table=next(e for e in json.loads((BULK/'parsed_tables.json').read_text(encoding='utf-8')) if e['resource']['id']=='01kpq04eg6gnd4avv5w2cnm2vz')['tables'][0]['rows']
    path=BULK/'resource_01kpq04eg6gnd4avv5w2cnm2vz.xlsx'
    dataset=json.loads((BULK/'dataset_01kpq01gwwdywymn5s72009f3n.json').read_text(encoding='utf-8'))['data']
    if dataset['metadata_kegiatan_statistik']['metadata']['tahun_kegiatan']!='2026':raise ValueError('Dataset year changed')
    for oid,rowno,expected,location in hospitals:
        cells=next(r['cells'] for r in table if r['row']==rowno)
        name=cells['A'+str(rowno)].strip(); address=cells['B'+str(rowno)].strip()
        if name!=expected:raise ValueError('Hospital row changed')
        decisions.append(common|{'id':oid,'reference_class':'Kesehatan','source_url':'https://medanterkini.medan.go.id/api/resources/file/01kpq04eg6gnd4avv5w2cnm2vz',
            'source_date':dataset['updated_at'][:10],'source_date_role':'2026 administrative inventory revision; metadata reference year 2026, not survey date',
            'evidence_file':path.relative_to(ref).as_posix(),'evidence_sha256':digest(path),
            'notes':f'Dinas Kesehatan administrative hospital inventory 2026, original XLSX sheet1 row {rowno}: {name}, {address}. Identity corroboration: {location}. Accepted broad institutional healthcare class only. Administrative compilation is independent of OSM; reference year fits the study window. Licence expiry fields may be old/blank and are not proof of current licence, operation or polygon extent. No coordinates used in RMSE.',
            'verified_name':name,'verified_address':address if oid!='way/1044794043' else '', 'corroborating_reference':location})
    parks=[
        ('way/28896327','Lapangan Merdeka','Jalan Balai Kota, Kesawan','lapangan_merdeka_dinas_pariwisata.html',None,
         ['Maret 2026','Ruang terbuka hijau','Jalan Balai Kota'],
         'Dinas Pariwisata describes the public square as an open green space and reports its use in March 2026. Name, city and location agree with inventory Taman Bermain 2020, sheet1 row 2. The old inventory is used only for identity; redevelopment means geometry must be checked separately.'),
        ('relation/7148314','Taman Ahmad Yani','','taman_ahmad_yani_pemko.html','2026-03-02',
         ['02 Maret 2026','Taman Ahmad Yani','mudik gratis'],
         'Pemko documents actual public activity at the named park in Medan on 2 Mar 2026; the independent Luas Taman Aktif inventory lists A. YANI in row 2. Accepted broad park use; no polygon extent or position inferred.'),
    ]
    for oid,name,address,filename,event_date,snippets,notes in parks:
        path=BULK/filename
        content=path.read_text(encoding='utf-8').casefold()
        if not all(text.casefold() in content for text in snippets):raise ValueError('Park source text changed: '+filename)
        meta=json.loads(path.with_name(path.name+'.manifest.json').read_text(encoding='utf-8'))
        decisions.append(common|{'id':oid,'reference_class':'Ruang Terbuka','source_url':meta['source_url'],
            'source_date':event_date or meta['acquired_at'][:10],
            'source_date_role':'Documented event date' if event_date else 'Registry capture date; report describes March 2026 without day',
            'evidence_file':path.relative_to(ref).as_posix(),'evidence_sha256':digest(path),'notes':notes,
            'verified_name':name,'verified_address':address})
    rail=BULK/'stasiun_medan_kai.html'
    rail_text=rail.read_text(encoding='utf-8')
    if not all(value in rail_text for value in ['Stasiun Medan','19 Juli 2026','997.723']):raise ValueError('KAI evidence changed')
    rail_meta=json.loads(rail.with_name(rail.name+'.manifest.json').read_text(encoding='utf-8'))
    decisions.append(common|{'id':'way/907968663','reference_class':'Transportasi',
        'source_url':rail_meta['source_url'],'source_date':'2026-07-19','source_date_role':'Operator publication reporting Sem. I 2026 passenger activity',
        'evidence_file':rail.relative_to(ref).as_posix(),'evidence_sha256':digest(rail),
        'notes':'Exact named Stasiun Medan and operator KAI match; the operator reports passenger activity in semester I 2026. Accepted station function only, not the separate Railink building, platforms, terminal footprint or position.',
        'verified_name':'Stasiun Medan'})
    existing={(r['kind'],r['id']) for r in observations}
    for d in decisions:
        if (d['kind'],d['id']) not in existing:observations.append(dict.fromkeys(fields,'')|{k:v for k,v in d.items() if k in fields})
    with (ref/'observations.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(observations)
    packet={'review_date':'2026-12-03','decision_basis':'Institutional thematic class based on current registry state or 2026 administrative inventory; not footprint/positional validation.',
            'decisions':decisions,'discrepancies':[{'id':'way/270038121','npsn':'10209861','status':'Merger / Tidak Aktif',
             'source_file':'bulk/school_current_10209861.html','source_sha256':digest(BULK/'school_current_10209861.html'),
             'decision':'Hold. Do not relabel as outside scope: the former campus may remain educational under a successor. Need successor identity and current use.'}]}
    (ref/'bulk_review_decisions.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2),encoding='utf-8')
    print('New documented decisions:',len(decisions),'Total observations:',len(observations),'Positional observations: 0')

if __name__=='__main__':main()
