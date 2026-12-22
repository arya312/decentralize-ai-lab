"""Strict synthetic evidence resolution: fail closed on ambiguity and malformed dates.

Demonstration only. This is neither legislation nor legal advice. Hash verification
establishes bytes against a trust root, not source authority.
"""
import json
from datetime import date
from pathlib import Path
from lab.regulatory import make_versions, digest, seal

def parse_iso(v):
    if not isinstance(v,str) or len(v)!=10:
        raise ValueError("expected YYYY-MM-DD")
    p=date.fromisoformat(v)
    if p.isoformat()!=v: raise ValueError("noncanonical date")
    return p

def strict_resolve(records, rule_id, as_of, known_on, trusted_manifest):
    try: target,cutoff=parse_iso(as_of),parse_iso(known_on)
    except (TypeError,ValueError): return {"status":"invalid_query"}
    eligible=[]; seen=set()
    for v in records:
        if v.get("rule_id")!=rule_id: continue
        try:
            effective,published=parse_iso(v["effective"]),parse_iso(v["published"])
            version=v["version"]
            if type(version) is not int or version<1: raise ValueError("version")
        except (TypeError,ValueError,KeyError):
            return {"status":"malformed_record"}
        key=f"{rule_id}:{version}"
        if key in seen: return {"status":"duplicate_version"}
        seen.add(key)
        if trusted_manifest.get(key)!=digest(v): return {"status":"unverified_record"}
        if effective<=target and published<=cutoff: eligible.append((effective,v))
    if not eligible: return {"status":"no_eligible_version"}
    newest=max(e for e,_ in eligible)
    tied=[v for e,v in eligible if e==newest]
    if len(tied)!=1: return {"status":"ambiguous_effective_date"}
    chosen=tied[0]
    if chosen.get("status")!="active":
        return {"status":"nonactive_version","version":chosen["version"]}
    return {"status":"selected","version":chosen["version"],"sha256":digest(chosen)}

def cases():
    base=make_versions()
    current=[v for v in base if v["rule_id"]=="DEMO-01"]
    yield "before_first",current,"2021-12-31","2021-12-31",seal(current),"no_eligible_version",None
    yield "day_before_effective",current,"2023-03-31","2023-03-31",seal(current),"selected",1
    yield "effective_boundary",current,"2023-04-01","2023-04-01",seal(current),"selected",2
    yield "historical_knowledge_cutoff",current,"2024-06-01","2022-12-31",seal(current),"selected",1
    yield "invalid_calendar_day",current,"2024-02-30","2024-06-01",seal(current),"invalid_query",None
    modified=[v.copy() for v in current];modified[2]["published"]="2024-02-31"
    yield "malformed_source_date",modified,"2025-01-01","2025-01-01",seal(modified),"malformed_record",None
    copied=current+[current[-1].copy()]
    yield "duplicate_key",copied,"2025-01-01","2025-01-01",seal(copied),"duplicate_version",None
    tied=[v.copy() for v in current];tied[1]["effective"]=tied[2]["effective"]
    yield "ambiguous_effective_day",tied,"2025-01-01","2025-01-01",seal(tied),"ambiguous_effective_date",None
    modified=[v.copy() for v in current];modified[-1]["text"]="altered"
    yield "tamper",modified,"2025-01-01","2025-01-01",seal(current),"unverified_record",None
    revoked=[v.copy() for v in current];revoked[-1]["status"]="inactive"
    yield "inactive_version",revoked,"2025-01-01","2025-01-01",seal(revoked),"nonactive_version",3

def run():
    out=[]
    for name,recs,on,known,manifest,expected,version in cases():
        actual=strict_resolve(recs,"DEMO-01",on,known,manifest)
        out.append({"case":name,"expected":expected,"expected_version":version,"actual":actual,
                    "passed":actual["status"]==expected and actual.get("version")==version})
    return {"scope":"Ten handcrafted fictional cases; no legal validation, independent trust root, or remote anchoring.",
            "passed":sum(c["passed"] for c in out),"total":len(out),"cases":out}

if __name__=="__main__":
    result=run(); Path("results/regulatory-edge.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    if result["passed"]!=result["total"]:raise SystemExit(1)
