"""Prepare or verify public fictional record artifacts offline. No network or wallet."""
import argparse,json,hashlib
from pathlib import Path
from lab.regulatory import make_versions,seal,canonical,digest
def prepare(target):
    target.mkdir(parents=True,exist_ok=True)
    versions=make_versions()
    manifest={"format":"demo-regulatory-v1","scope":"fictional records only; not legislation or legal advice",
              "algorithm":"SHA-256 of sorted-key compact UTF-8 JSON","records":seal(versions)}
    (target/'records.json').write_bytes(canonical(versions))
    (target/'manifest.json').write_bytes(canonical(manifest))
    print('manifest SHA-256:',hashlib.sha256((target/'manifest.json').read_bytes()).hexdigest())
    return manifest
def verify(target,expected):
    raw=(target/'manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('manifest digest mismatch')
    manifest=json.loads(raw); records=json.loads((target/'records.json').read_bytes())
    actual=seal(records)
    if actual!=manifest['records'] or len(actual)!=len(records):raise ValueError('record digest mismatch or duplicate key')
    return len(records)
def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','verify']);p.add_argument('--path',type=Path,default=Path('results/cla-anchor'));p.add_argument('--expected-sha256')
    a=p.parse_args()
    if a.action=='prepare':prepare(a.path)
    else:
        if not a.expected_sha256: p.error('verify requires an independently trusted --expected-sha256')
        print(f'verified {verify(a.path,a.expected_sha256)} fictional records')
if __name__=='__main__':main()
