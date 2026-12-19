"""Verify archived evidence file checksums against evidence/evidence_register.csv."""
import csv
import hashlib
import json
from pathlib import Path

REGISTER = Path('evidence/evidence_register.csv')

def verify_register(register=REGISTER):
    register = Path(register)
    root = register.parent.parent
    results = []
    with register.open(newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            relative = row.get('local_private_path', '').strip()
            if not relative:
                results.append({'source_id':row['source_id'],'status':'NOT_ARCHIVED'})
                continue
            path = root / relative
            if not path.is_file():
                raise FileNotFoundError(f"Missing archived evidence: {path}")
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != row.get('sha256'):
                raise ValueError(f"Evidence checksum mismatch: {row['source_id']}")
            if int(row.get('file_bytes') or -1) != path.stat().st_size:
                raise ValueError(f"Evidence size mismatch: {row['source_id']}")
            results.append({'source_id':row['source_id'],'status':'CHECKSUM_MATCH'})
    return {'archived_verified':sum(x['status']=='CHECKSUM_MATCH' for x in results),
            'not_archived':sum(x['status']=='NOT_ARCHIVED' for x in results),
            'sources':results}

if __name__ == '__main__':
    report=verify_register()
    print(json.dumps(report,indent=2))
