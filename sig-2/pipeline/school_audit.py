"""Census of matchable school identities; keep positional agreement distinct from accuracy."""
import hashlib
import json
import math
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from html.parser import HTMLParser
from .config import REF, OUT, CLEAN
from .metrics import classification, position, moran
from .spatial import TO_UTM
from .evaluate import write_csv


class RegisterRows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.row=self.cell=None

    def handle_starttag(self, tag, attrs):
        if tag=='tr': self.row=[]
        if tag=='td' and self.row is not None: self.cell=[]

    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)

    def handle_endtag(self, tag):
        if tag=='td' and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()))
            self.cell=None
        if tag=='tr' and self.row is not None:
            if len(self.row)==7 and re.fullmatch(r'[A-Z0-9]{8}',self.row[1]): self.rows.append(self.row)
            self.row=None


def name_key(name):
    name=unicodedata.normalize('NFKC',name or '').casefold()
    name=re.sub(r'\b(sd|smp|sma|smk)(n|s)\b',r'\1',name)
    name=re.sub(r'\b(upt|negeri|swasta)\b',' ',name)
    name=' '.join(re.findall(r'[a-z0-9]+',name))
    name=re.sub(r'(^medan\s+|\s+medan$)','',name)
    tokens=name.split()
    if len(tokens)<2 or all(token in {'sekolah','sd','smp','sma','smk','tk','paud','kb','mts','ma','mi','medan'} for token in tokens):return ''
    return name


def school_audit(records):
    folder=REF/'bulk'
    pages=sorted(folder.glob('register_*.html'))
    if not pages:return None
    if len(pages)!=63:raise ValueError('School register incomplete: expected 63 district/group pages')
    ids={}
    by_name=defaultdict(set)
    for page in pages:
        meta=json.loads(page.with_name(page.name+'.manifest.json').read_text(encoding='utf-8'))
        content=page.read_bytes()
        if hashlib.sha256(content).hexdigest()!=meta['sha256']:raise ValueError(f'Changed school register: {page.name}')
        parser=RegisterRows(); parser.feed(content.decode('utf-8'))
        if not parser.rows:raise ValueError(f'No registry rows parsed: {page.name}')
        for _,npsn,name,form,status,address,locality in parser.rows:
            entry={'npsn':npsn,'name':name,'form':form,'status':status,'address':address,'kelurahan':locality,
                   'source_file':'bulk/'+page.name,'sha256':meta['sha256'],'source_url':meta['source_url'],'captured_at':meta['acquired_at']}
            if npsn in ids and any(ids[npsn][k]!=entry[k] for k in ['name','form','status','address']):raise ValueError(f'Conflicting official school record: {npsn}')
            ids[npsn]=entry
            if name_key(name):by_name[name_key(name)].add(npsn)

    def identify(name,npsn=''):
        key=name_key(name)
        matches=by_name.get(key,set())
        if npsn in ids and (not matches or npsn in matches):return npsn,'NPSN eksplisit'
        if not npsn and len(matches)==1:return next(iter(matches)),'Nama unik setelah normalisasi'
        return '', 'Konflik NPSN' if npsn else 'Nama ambigu' if matches else 'Tidak cocok'

    coordinates=defaultdict(lambda: defaultdict(list))
    bkad='PENDIDIKAN_PT_50K_original_precision.geojson'
    for f in json.loads((folder/bkad).read_text(encoding='utf-8'))['features']:
        npsn,_=identify(f['properties'].get('NAMOBJ'))
        lon,lat=f['geometry']['coordinates']
        if npsn and 96<lon<102 and 0<lat<10:
            coordinates[npsn]['BKAD'].append((lon,lat,str(f['id']),'bulk/geoportal_PENDIDIKAN_PT_50K.zip','Publikasi 2025; survei tidak diketahui'))
    for row in json.loads((folder/'reference_index.json').read_text(encoding='utf-8')):
        if row['category']!='Pendidikan' or 'lon' not in row:continue
        npsn,_=identify(row['name'],row['npsn'])
        if npsn:
            coordinates[npsn]['Tabel Pemko'].append((row['lon'],row['lat'],row['ref_id'],row['source_file'],row['period_raw']))

    reviews=[]; matched_groups=Counter(); scope=[]
    for record in records:
        if record['tags'].get('amenity') not in ('school','kindergarten'):continue
        scope.append(record)
        npsn,rule=identify(record['name'],str(record['tags'].get('ref:npsn','')).strip())
        geom='Titik' if record['geometry_type']=='Point' else 'Poligon'
        if npsn:matched_groups[(npsn,geom)]+=1
        reviews.append({'osm_id':record['id'],'geom':geom,'osm_name':record['name'],'npsn':npsn,'rule':rule})

    by_id={record['id']:record for record in scope}
    matched=[]; deltas=[]; starts=[]; segments=[]; matched_polygons=[]; status_pairs=[]
    shift_rows=[]
    for row in reviews:
        npsn=row['npsn']
        if not npsn:continue
        if matched_groups[(npsn,row['geom'])]>1:
            row['rule']='Tertahan: lebih dari satu objek OSM sejenis untuk institusi ini'
            continue
        row['registry']=ids[npsn]
        matched.append(row)
        record=by_id[row['osm_id']]
        if row['geom']=='Poligon':
            from shapely.geometry import mapping
            matched_polygons.append({'type':'Feature','geometry':mapping(record['geometry']),
                                     'properties':{'osm_id':row['osm_id'],'osm_name':row['osm_name'],**ids[npsn],
                                                   'evidence_role':'Identitas institusi; batas tidak divalidasi'}})
        operator=record['tags'].get('operator:type','')
        predicted={'government':'NEGERI','private':'SWASTA'}.get(operator)
        if row['geom']=='Poligon' and predicted and ids[npsn]['status'] in ('NEGERI','SWASTA'):
            row['operator_comparison']=predicted
            status_pairs.append((ids[npsn]['status'],predicted))
        if row['geom']!='Titik' or npsn not in coordinates:continue
        reference=coordinates[npsn]
        source='BKAD' if 'BKAD' in reference else 'Tabel Pemko'
        candidates=reference[source]
        if len({(r[0],r[1]) for r in candidates})!=1:
            row['coordinate_status']='Tertahan: lebih dari satu lokasi referensi';continue
        lon,lat,ref_id,ref_file,period=sorted(candidates)[0]
        origin=record['geometry']; ox,oy=TO_UTM(origin.x,origin.y); rx,ry=TO_UTM(lon,lat)
        dx,dy=rx-ox,ry-oy
        distance=math.hypot(dx,dy)
        # Keep exact matches in the ledger. Do not use them as independent corroboration.
        used=(origin.x,origin.y)!=(lon,lat)
        result={'osm_id':row['osm_id'],'npsn':npsn,'school':ids[npsn]['name'],'group':source,
                'reference_id':ref_id,'reference_file':ref_file,'reference_period':period,
                'osm_lon':origin.x,'osm_lat':origin.y,'reference_lon':lon,'reference_lat':lat,
                'dx_m':dx,'dy_m':dy,'distance_m':distance,'used_in_agreement':used}
        shift_rows.append(result)
        if not used:continue
        deltas.append((dx,dy));starts.append((ox,oy))
        segments.append({'type':'Feature','properties':result,'geometry':{'type':'LineString','coordinates':[[origin.x,origin.y],[lon,lat]]}})

    def save(path,payload): path.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    save(OUT/'school_identity_census.json',reviews)
    save(CLEAN/'school_agreement_lines.geojson',{'type':'FeatureCollection','features':segments})
    save(CLEAN/'school_register_polygons.geojson',{'type':'FeatureCollection','features':matched_polygons})
    if shift_rows:write_csv(OUT/'school_agreement_pairs.csv',shift_rows,list(shift_rows[0]))
    values=position(deltas)
    for key in ['ce90_estimate','mean_dx_ci95','mean_dy_ci95']:values.pop(key)
    magnitudes=[math.hypot(x,y) for x,y in deltas]
    values['median_m']=statistics.median(magnitudes) if magnitudes else None
    pattern=moran(starts,magnitudes)
    if pattern.get('i') is not None:
        pattern['interpretation']='Eksploratif pada pasangan yang dapat dicocokkan; sumber, konsentrasi wilayah dan periode dapat berkontribusi.'
    concordance=classification(status_pairs,['NEGERI','SWASTA'])
    result={'registry_pages':len(pages),'registry_institutions':len(ids),
            'scope':dict(Counter(row['geom'] for row in reviews)),
            'matched':dict(Counter(row['geom'] for row in matched)),
            'matched_unique_institutions':len({row['npsn'] for row in matched}),
            'identity_rules':dict(Counter(row['rule'] for row in reviews)),
            'pairs_before_exact_coordinate_exclusion':len(shift_rows),
            'coordinate_sources':dict(Counter(r['group'] for r in shift_rows if r['used_in_agreement'])),
            'agreement_m':values,'spatial_pattern':pattern,
            'operator_labels':['NEGERI','SWASTA'],'operator_subset':concordance,
            'limitation':'Kecocokan daftar institusi dan selisih titik antarsumber; tidak mengesahkan batas poligon, status operasi lapangan, titik homolog, atau akurasi absolut.'}
    save(OUT/'school_audit.json',result)
    return result


if __name__=='__main__':
    from shapely.geometry import shape

    features=json.loads((CLEAN/'facilities.geojson').read_text(encoding='utf-8'))['features']
    records=[f['properties']|{'geometry':shape(f['geometry'])} for f in features]
    print(json.dumps(school_audit(records),ensure_ascii=True),flush=True)
