"""Local evidence is immutable by hash; declarations still require scientific review."""
import hashlib
from pathlib import Path
from urllib.parse import urlparse

def check_evidence(row, root):
    reasons=[]
    name=row.get('evidence_file','').strip()
    digest=row.get('evidence_sha256','').strip().lower()
    if not name or not digest:
        return ['Local evidence file and SHA-256 are required']
    target=(root/name).resolve()
    if Path(name).is_absolute() or not target.is_relative_to(root.resolve()):
        return ['Evidence path must stay inside data/references']
    if not target.is_file():
        return ['Evidence file missing']
    if hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
        reasons.append('Evidence SHA-256 mismatch')
    source=row.get('source_url','').strip()
    if source:
        parsed=urlparse(source)
        if parsed.scheme!='https' or not parsed.hostname:
            reasons.append('Remote evidence source must use HTTPS')
        if any(x in (parsed.hostname or '').lower() for x in ['openstreetmap','overpass','geofabrik']):
            reasons.append('OSM-derived evidence is not independent')
    if row.get('evidence_kind') not in ['official_document','verified_imagery','field_survey']:
        reasons.append('Evidence kind must be declared')
    if not source and row.get('evidence_kind')!='field_survey':
        reasons.append('Non-survey evidence needs its original source URL')
    if row.get('evidence_kind')=='field_survey':
        for field in ['survey_method','instrument_id','source_crs','point_definition']:
            if not row.get(field,'').strip():
                reasons.append(field+' required for field survey')
    return reasons
