"""Package local source and evidence for hand-off; not an online publication."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
INCLUDE=['index.html','README.md','package.json','package-lock.json','.gitignore','.github','.vscode','assets','pipeline','scripts','tests','tools','data/raw','data/clean','data/references','data/README.md','outputs','qgis','docs']
EXCLUDE={'__pycache__','download_osm.py','probe_sources.py'}

def main():
    destination=ROOT/'deliverables'
    destination.mkdir(exist_ok=True)
    archive=destination/'GeoMedan-SIG-2.zip'
    count=0
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as out:
        for name in INCLUDE:
            target=ROOT/name
            paths=target.rglob('*') if target.is_dir() else [target]
            for p in paths:
                if not p.is_file() or any(part in EXCLUDE for part in p.parts):
                    continue
                if p.name.endswith(('.pyc','.qgz~','-wal','-shm')):
                    continue
                out.write(p,'GeoMedan-SIG-2/'+p.relative_to(ROOT).as_posix())
                count+=1
    with zipfile.ZipFile(archive) as check:
        assert check.testzip() is None
    result={'archive':archive.name,'files':count,'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}
    (destination/'SHA256.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
