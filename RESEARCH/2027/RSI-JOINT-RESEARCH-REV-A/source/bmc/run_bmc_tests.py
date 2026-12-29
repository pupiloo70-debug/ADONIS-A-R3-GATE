"""Run fixed synthetic inputs and independently specified expected outputs."""
import json, sys, hashlib
from pathlib import Path
from bmc_reference_guard import evaluate
R=Path(__file__).resolve().parent
cases=json.loads((R/'BMC-SYNTHETIC-FIXTURES-REV-A.json').read_text())
rows=[]
for c in cases:
    actual=evaluate(c['input'])
    expected={**c['expected'],'automatic_guilt':False,'automatic_immunity':False,'enforcement_executed':False,'total_score':None}
    mismatches={k:{'expected':val,'actual':actual.get(k)} for k,val in expected.items() if k not in actual or actual[k]!=val}
    rows.append({'id':c['id'],'description':c['description'],'input':c['input'],'expected':expected,'actual':actual,'status':'FAIL' if mismatches else 'PASS','mismatches':mismatches})
passed=sum(r['status']=='PASS' for r in rows)
receipt={'schema':'SGP-QSV-BMC-SYNTHETIC-TEST-RECEIPT/1.0','record_date':'2026-12-27','scope':'LOCAL_SYNTHETIC_REFERENCE_EVALUATOR_ONLY','python_version':sys.version.split()[0],'cases':len(rows),'passed':passed,'failed':len(rows)-passed,'input_hashes':{n:hashlib.sha256((R/n).read_bytes()).hexdigest() for n in ['bmc_reference_guard.py','run_bmc_tests.py','BMC-SYNTHETIC-FIXTURES-REV-A.json']},'real_world_evidence_verified':False,'centralcore_integrated':False,'operational_deployment_verified':False,'results':rows}
(R/'BMC-SYNTHETIC-TEST-RECEIPT-REV-A.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(f'{passed}/{len(rows)} PASS; {len(rows)-passed} FAIL')
for row in rows: print(row['id'],row['status'])
sys.exit(bool(len(rows)-passed))
