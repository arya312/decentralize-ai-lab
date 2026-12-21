"""Synthetic, non-legal temporal resolver and tamper-evident evidence receipts."""
from __future__ import annotations
import hashlib,json,copy,time
from datetime import date

def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
def digest(v):
    return hashlib.sha256(canonical(v)).hexdigest()

def make_versions():
    return [{"rule_id":f"DEMO-{i:02}","version":j,"published":f"202{j+1}-01-01",
             "effective":f"202{j+1}-04-01","text":f"Fictional reporting rule {i}; submission window is {30+j*10+i} days.",
             "source":"synthetic://demo-not-law","status":"active"}
            for i in range(1,9) for j in range(1,4)]

def seal(versions):
    return {f"{v['rule_id']}:{v['version']}":digest(v) for v in versions}

def resolve(versions, rule_id, on, known_on=None):
    known_on=known_on or on
    eligible=[v for v in versions if v['rule_id']==rule_id and v['effective']<=on and v['published']<=known_on]
    return max(eligible,key=lambda v:(v['effective'],v['version'])) if eligible else None

def receipt(v,on,known_on,manifest):
    key=f"{v['rule_id']}:{v['version']}"
    return {"query_as_of":on,"known_on":known_on,"version_key":key,"record_sha256":digest(v),
            "manifest_sha256":digest(manifest),"verified":manifest.get(key)==digest(v)}

def measure():
    versions=make_versions(); manifest=seal(versions)
    cases=[]
    for i in range(1,9):
        for when,expected in [("2022-06-01",1),("2023-02-01",1),("2023-05-01",2),("2024-02-01",2),("2024-05-01",3),("2025-01-01",3)]:
            rule=f"DEMO-{i:02}"; v=resolve(versions,rule,when)
            latest=max((x for x in versions if x['rule_id']==rule),key=lambda x:x['version'])
            cases.append({"rule":rule,"as_of":when,"expected_version":expected,"selected":v['version'],"latest":latest['version']})
    tamper_detected=0
    for v in versions:
        changed=copy.deepcopy(v); changed['text']+=' ALTERED'
        tamper_detected+=not receipt(changed,'2025-01-01','2025-01-01',manifest)['verified']
    chosen=resolve(versions,'DEMO-01','2023-02-01')
    return {"dataset":"Fictional regulatory versions; no real legal advice or legislation.",
      "versions":versions,"manifest":manifest,"manifest_sha256":digest(manifest),"cases":cases,
      "as_of_correct":sum(c['selected']==c['expected_version'] for c in cases),
      "latest_correct":sum(c['latest']==c['expected_version'] for c in cases),"total":len(cases),
      "tamper_detected":tamper_detected,"tamper_trials":len(versions),
      "sample_receipt":receipt(chosen,'2023-02-01','2023-02-01',manifest),
      "scope":"Local SHA-256 against a trusted manifest; no signing, Arweave upload, legal validation or LLM tested."}
