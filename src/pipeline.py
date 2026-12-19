"""Rebuild the ATLAS reference analysis from private source inputs.

No scraping or network access. All stages fail fast on invalid input.
"""
import argparse
import json
import hashlib
from pathlib import Path
from . import market_data, market_integration, diesel_duty, wholesale_bridge, historical_research, rba_source, evidence_integrity

def sha256(path):
    h=hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--aip', default='data/raw/AIP_TGP_Data_11-Dec-2026.xlsx')
    p.add_argument('--fx', default='data/raw/audusd_daily.csv')
    p.add_argument('--output', default='data/processed')
    args=p.parse_args()
    for path in (args.aip, args.fx, 'config/diesel_duty_2023_2025.csv', 'config/bridge_scenarios.json','config/integrated_transaction_example.json'):
        if not Path(path).is_file():
            p.error(f'Missing required input: {path}')
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    print('ATLAS reproducible research pipeline')
    print('Source verification: archived evidence checksums', flush=True)
    evidence_audit=evidence_integrity.verify_register()
    (out/'evidence_integrity_audit.json').write_text(json.dumps(evidence_audit,indent=2)+'\n',encoding='utf-8')
    print('Source verification: RBA archived workbooks -> cleaned FX CSV', flush=True)
    rba_audit = rba_source.verify(target=args.fx)
    (out/'rba_source_audit.json').write_text(json.dumps(rba_audit,indent=2)+'\n',encoding='utf-8')
    # Call the public CLI entrypoints in-process, with deterministic argument lists.
    import subprocess,sys
    commands=[
        [sys.executable, '-B','-m','src.market_data','--input',args.aip,'--output',str(out)],
        [sys.executable, '-B','-m','src.market_integration','--tgp',str(out/'sydney_diesel_weekly.csv'),'--fx',args.fx,'--fx-source','RBA F11.1 FXRUSD','--output',str(out)],
        [sys.executable, '-B','-m','src.diesel_duty','--input',str(out/'d1_sydney_weekly_reference.csv'),'--output',str(out/'d2_duty_annotated_reference.csv')],
        [sys.executable, '-B','-m','src.wholesale_bridge','--input',str(out/'d2_duty_annotated_reference.csv'),'--output-dir',str(out)],
        [sys.executable, '-B','-m','src.historical_research','--input',str(out/'d2_duty_annotated_reference.csv'),'--output-dir',str(out)],
        [sys.executable, '-B','-m','src.time_aware','--input',str(out/'d2_duty_annotated_reference.csv'),'--output',str(out/'d44g_time_aware.json')],
        [sys.executable, '-B','-m','src.robustness','--input',str(out/'d2_duty_annotated_reference.csv'),'--output-dir',str(out)],
    ]
    for i,command in enumerate(commands,1):
        print(f'Stage {i}/{len(commands)}: {command[2]}',flush=True)
        subprocess.run(command,check=True)
    source_files=[args.aip,args.fx,'config/diesel_duty_2023_2025.csv','config/bridge_scenarios.json','config/integrated_transaction_example.json']
    manifest={'classification':'SCENARIO_ANALYSIS_NOT_EXECUTABLE','source_sha256':{str(p):sha256(p) for p in source_files},'source_count':len(source_files), 'rba_source_verification':'PASS', 'rba_original_source_sha256':rba_audit['source_sha256'],'steps':[c[2] for c in commands], 'review_required':['Verify statutory duty rates and customs quantity basis against original government notices','Confirm density and pricing basis','Confirm data redistribution rights','Do not describe TGP-based thresholds as arbitrage profits']}
    (out/'pipeline_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print('Complete: '+str(out/'pipeline_manifest.json'))
if __name__=='__main__':main()
