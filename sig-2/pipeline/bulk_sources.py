"""Cache public bulk-reference endpoints, with original bytes and acquisition evidence."""
import hashlib
import json
import urllib.request
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
BULK=ROOT/'data/references/bulk'

def fetch(item):
    name,url=item
    BULK.mkdir(parents=True,exist_ok=True)
    target=BULK/name
    manifest=target.with_name(target.name+'.manifest.json')
    if target.exists() and manifest.exists():
        return json.loads(manifest.read_text(encoding='utf-8'))
    record={'source_url':url,'acquired_at':datetime.now(timezone.utc).isoformat(),'file':name}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'GeoMedan SIG academic research; public reference acquisition'})
        with urllib.request.urlopen(req,timeout=30) as response:
            payload=response.read()
            record.update(status=response.status,content_type=response.headers.get('Content-Type'),final_url=response.url)
        target.write_bytes(payload)
        record.update(bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
    except Exception as exc:
        record.update(status='failed',error=str(exc))
    manifest.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    return record

def acquire(items):
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(fetch,items))
    for r in results:print(json.dumps(r,ensure_ascii=True),flush=True)
    return results

if __name__=='__main__':
    acquire([
        ('geoportal_catalog.html','https://geoportal.medan.go.id/main/katalog'),
        ('medanterkini_datasets.json','https://medanterkini.medan.go.id/api/datasets'),
        ('medanterkini_api.html','https://medanterkini.medan.go.id/dokumentasi-api'),
        ('siabang_map.html','https://map.siabang-pemkomedan.web.id/'),
        ('education_dikdas_medan.html','https://referensi.data.kemendikdasmen.go.id/pendidikan/dikdas/076000/2'),
        ('geoportal_wfs.xml','https://geoportal.medan.go.id/geoserver/ows?service=WFS&version=2.0.0&request=GetCapabilities'),
    ])
