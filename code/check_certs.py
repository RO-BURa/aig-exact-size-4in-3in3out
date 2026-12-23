#!/usr/bin/env python3
"""Check that the shipped CNF and (xz-compressed) DRAT files in certs/ are the ones recorded in results/:
same SHA-256 as the recorded CNF and proof (whose drat-trim check passed when it was produced).
usage: check_certs.py ROOT"""
import sys, os, json, glob, hashlib, lzma
root = sys.argv[1]
rec = {}
for fn in ('table.jsonl', 'table_hard.jsonl'):
    for l in open(os.path.join(root, 'results', fn)):
        r = json.loads(l)
        for s in r['steps']:
            if s['status'] == 'UNSAT':
                rec[f"npn4/f{r['f'][2:]}_k{s['k']}"] = s
for p in glob.glob(os.path.join(root, 'results', 'b33_*.jsonl')):
    for l in open(p):
        r = json.loads(l)
        for s in r['steps']:
            if s['status'] == 'UNSAT':
                rec[f"b33/c{r['index']}_k{s['k']}"] = s
                rec[f"b33/c{r['index']}/k{s['k']}"] = s
def sha(fh):
    h = hashlib.sha256()
    for c in iter(lambda: fh.read(1 << 20), b''):
        h.update(c)
    return h.hexdigest()
ok = bad = 0
for cnf in sorted(glob.glob(os.path.join(root, 'certs', '**', '*.cnf'), recursive=True)):
    key = os.path.relpath(cnf, os.path.join(root, 'certs'))[:-4]
    s = rec[key]
    good = sha(open(cnf, 'rb')) == s['cnf_sha256'] and s['drat_trim'] is True
    pr = cnf[:-4] + '.drat.xz'
    good = good and sha(lzma.open(pr)) == s['drat_sha256']
    print(key, 'OK' if good else 'MISMATCH', s['drat_bytes'], 'bytes', flush=True)
    ok += good; bad += not good
print('certificates OK:', ok, 'mismatches:', bad)
