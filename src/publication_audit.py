"""Fail-closed publication evidence gate. Does not certify substantive legal correctness."""
import json
from pathlib import Path
from .evidence_integrity import verify_register

def audit(register=Path("evidence/evidence_register.csv")):
    import csv
    with open(register, newline="", encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    integrity=verify_register(register)
    pending=[{ "source_id":r["source_id"],"status":r["evidence_status"]} for r in rows if not r.get("local_private_path") or "NOT_" in r["evidence_status"] or r["evidence_status"] in ("DOCUMENT_NOT_ARCHIVED",)]
    return {"publication_ready":False, "integrity":integrity, "pending_documentary_evidence":pending, "other_open_gates":["Customs quantity legal applicability", "Historical 15C customs measurement requirement", "Historical freight/terminal commercial calibration", "AIP redistribution rights", "Pricing observation availability timestamps", "GST eligibility and working capital assumptions"]}

if __name__=="__main__":
    report=audit()
    print(json.dumps(report,indent=2))
