"""Acquire entire catalogues and selected object-level datasets, never auto-accept truth."""
import json
import re
from pipeline.bulk_sources import BULK, acquire

acquire([('geoportal_catalog.json','https://geoportal.medan.go.id/api/record/publik/katalog?page=0&size=100&keyword=')])
catalog=json.loads((BULK/'medanterkini_datasets.json').read_text(encoding='utf-8'))['data']
terms=re.compile(r'(daftar.*(alamat|rumah sakit|sekolah)|objek lokasi|data sekolah|data.*taman|ruang terbuka hijau|lokasi.*(halte|terminal|puskesmas))',re.I)
selected=[d for d in catalog if terms.search(d['title'])]
(BULK/'selected_catalog.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding='utf-8')
for d in selected:print(d['id'],d['title'],flush=True)
acquire([(f"dataset_{d['id']}.json",f"https://medanterkini.medan.go.id/api/datasets/{d['id']}") for d in selected])
acquire([
    ('medanterkini_resources.json','https://medanterkini.medan.go.id/api/resources'),
    ('geoportal_app.js','https://geoportal.medan.go.id/main/static/js/main.466bd1ae.js'),
])
resources=json.loads((BULK/'medanterkini_resources.json').read_text(encoding='utf-8'))['data']
ids={d['id'] for d in selected if re.search(r'sekolah|rumah sakit',d['title'],re.I)}
resources=[r for r in resources if r['dataset_id'] in ids]
(BULK/'selected_resources.json').write_text(json.dumps(resources,ensure_ascii=False,indent=2),encoding='utf-8')
acquire([(f"resource_{r['id']}.{r['format']}",f"https://medanterkini.medan.go.id/api/resources/file/{r['id']}") for r in resources])
acquire([(f'geoportal_{name}',f'https://geoportal.medan.go.id/main/static/js/{name}') for name in ['141.03f00aeb.chunk.js','869.1a498c31.chunk.js','845.a002db7a.chunk.js','138.be22780a.chunk.js','590.4da159c2.chunk.js']])
acquire([(f'geoportal_{layer}.zip',f'https://geoportal.medan.go.id/geoserver/palapa/ows?service=WFS&version=2.0.0&request=GetFeature&typeName=palapa:{layer}&outputFormat=shape-zip') for layer in ['PENDIDIKAN_PT_50K','RTH_KOTA_MEDAN_AR']])
acquire([(f'geoportal_{layer}.geojson',f'https://geoportal.medan.go.id/geoserver/palapa/ows?service=WFS&version=2.0.0&request=GetFeature&typeName=palapa:{layer}&outputFormat=application/json&srsName=EPSG:4326') for layer in ['PENDIDIKAN_PT_50K','RTH_KOTA_MEDAN_AR']])
from urllib.parse import urlencode
acquire([(f'geoportal_{layer}_metadata.xml','https://geoportal.medan.go.id/csw/?'+urlencode({'service':'CSW','version':'2.0.2','request':'GetRecordById','elementSetName':'full','id':label})) for layer,label in [('education','PENDIDIKAN PT'),('rth','RTH KOTA MEDAN AR')]])
acquire([('big_imagery_services.json','https://geoservices.big.go.id/raster/rest/services/IMAGERY?f=pjson')])
acquire([(f'big_{name}.json',f'https://geoservices.big.go.id/raster/rest/services/IMAGERY/{name}/ImageServer?f=pjson') for name in ['FU_2011_KotaMedan','CTSRT_2018_SUMATERA','CTSRT_2019_SUMUT1','CTSRT_2019_SUMUT2']])
acquire([
    ('lapangan_merdeka_dinas_pariwisata.html','https://medantourism.medan.go.id/destinasi_wisata/public/detail/17'),
    ('taman_ahmad_yani_pemko.html','https://portal.medan.go.id/index.php/berita/masyarakat-serbu-program-mudik-gratis-bareng-pemko-medan-2026-kuota-4000-kursi-ludes-dalam-sekejap__read5982.html'),
    ('stasiun_medan_kai.html','https://www.kai.id/publikasi/artikel-berita/764-juta-aktivitas-naik-turun-tercatat-di-75-stasiun-sumatra-tak-cuma-di-kota-besar'),
])
park_ids=['01jsdvafmjpfc8nfy9bsn7j83s','01jsdtgx4e16y5ebc7k1d22qp6','01jsbapsst3wvzhe7enpdj0de4']
acquire([(f'dataset_{i}.json',f'https://medanterkini.medan.go.id/api/datasets/{i}') for i in park_ids])
park_resources=[r for r in json.loads((BULK/'medanterkini_resources.json').read_text(encoding='utf-8'))['data'] if r['dataset_id'] in park_ids]
(BULK/'park_resources.json').write_text(json.dumps(park_resources,ensure_ascii=False,indent=2),encoding='utf-8')
acquire([(f"resource_{r['id']}.{r['format']}",f"https://medanterkini.medan.go.id/api/resources/file/{r['id']}") for r in park_resources])
