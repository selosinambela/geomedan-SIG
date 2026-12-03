"""Acquire independent official evidence with reproducible requests and hashes."""
import hashlib
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from .config import REF

BIG='https://geoservices.big.go.id/rbi/rest/services/BATASWILAYAH/BATAS_KABKOTA_AR/MapServer'

def acquire_official(refresh=False):
    REF.mkdir(parents=True,exist_ok=True)
    log=[]
    def fetch(name,url):
        target=REF/name
        if target.exists() and not refresh:
            payload=target.read_bytes(); status='cached'
        else:
            try:
                request=urllib.request.Request(url,headers={'User-Agent':'GeoMedan academic quality study/2.0'})
                with urllib.request.urlopen(request,timeout=25) as response:
                    payload=response.read()
                # Only complete responses are persisted; HTTP errors never become data.
                if name.endswith(('.json','.geojson')):
                    data=json.loads(payload)
                    if 'error' in data:raise ValueError(str(data['error']))
                target.write_bytes(payload);status='downloaded'
            except Exception as exc:
                log.append({'url':url,'status':'failed','error':str(exc)})
                return None
        log.append({'url':url,'file':name,'status':status,'sha256':hashlib.sha256(payload).hexdigest()})
        return payload
    service=fetch('big_boundary_service.json',BIG+'?f=pjson')
    fetch('big_boundary_layer.json',BIG+'/0?f=pjson')
    query=urllib.parse.urlencode({'where':"NAMOBJ = 'Kota Medan' OR NAMOBJ = 'Medan'",'outFields':'*','returnGeometry':'true','outSR':'4326','returnZ':'false','f':'geojson'})
    url=BIG+'/0/query?'+query
    payload=fetch('big_medan_boundary.geojson',url)
    if payload:
        data=json.loads(payload)
        if len(data.get('features',[]))!=1:raise ValueError('Expected exactly one official Medan boundary')
        manifest={'source_url':url,'agency':'Badan Informasi Geospasial','edition':json.loads(service).get('serviceDescription') if service else None,
                  'crs':'EPSG:4326','sha256':hashlib.sha256(payload).hexdigest(),'acquired_at':datetime.now(timezone.utc).isoformat(),
                  'license':'Ketentuan BIG; tidak diberi lisensi ODbL','role':'Independent boundary comparison; not facility positional ground truth'}
        manifest_path=REF/'big_medan_boundary.manifest.json'
        if refresh or not manifest_path.exists():manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # Service discovery and dated official pages remain candidates, never implicit observations.
    fetch('big_rbi_services.json','https://geoservices.big.go.id/rbi/rest/services?f=pjson')
    fetch('big_facility_services.json','https://geoservices.big.go.id/rbi/rest/services/BANGUNANDANFASUM?f=pjson')
    fetch('big_database_services.json','https://geoservices.big.go.id/rbi/rest/services/DATABASE?f=pjson')
    fetch('education_medan.html','https://referensi.data.kemendikdasmen.go.id/satpen/cari?q=Medan')
    fetch('santo_thomas_detail.html','https://referensi.data.kemendikdasmen.go.id/satpen/detail/10211008')
    candidates=json.loads((REF/'official_evidence.json').read_text(encoding='utf-8'))['sources']
    for source in candidates:
        if source['id'] in ['kemenkes_adam_malik','kemendikdasmen_sman2','pemko_taman_2022']:
            fetch('evidence_'+source['id']+'.html',source['url'])
    result={'checked_at':datetime.now(timezone.utc).isoformat(),'requests':log,
            'acceptance':'Acquisition does not establish homology, accuracy, date compatibility or object identity; no rows auto-accepted.'}
    (REF/'research_attempts.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

if __name__=='__main__':
    print(json.dumps(acquire_official(),indent=2))
