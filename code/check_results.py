#!/usr/bin/env python3
"""Standalone check of the result files (Python standard library only).

1. Every circuit in results/*.jsonl is simulated row by row as an AIG
   (AND gates with explicit inversions) and must compute its target.
2. The CNF of each recorded UNSAT step is rebuilt from the encoder and its SHA-256 must match
   the recorded value, so a shipped or regenerated proof refers to exactly that formula.
   (Use --rehash-limit to rebuild only a sample; default: all.)

usage: check_results.py RESULTS_DIR [--rehash-limit N]
"""
import sys, os, json, glob, hashlib, argparse, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aig_enc import encode
from aig_enc_multi import encode_multi
from table import first_pairs as fp4
from b33_run import first_pairs as fp3

TYPES = {(0, 0, 1): (0, 0, 0), (0, 1, 0): (0, 1, 0), (1, 0, 0): (1, 0, 0), (1, 1, 1): (1, 1, 1)}


def run_aig(gates, n):
    """gates [(j, l, type)]; returns list of per-node truth tables (normalised gate values)"""
    tabs = [0] * (n + len(gates))
    for t in range(1 << n):
        v = [(t >> i) & 1 for i in range(n)]
        for j, l, typ in gates:
            pj, pl, inv = TYPES[tuple(typ)]          # AND(v_j ^ pj, v_l ^ pl) ^ inv
            v.append(((v[j] ^ pj) & (v[l] ^ pl)) ^ inv)
        for i, x in enumerate(v):
            tabs[i] |= x << t
    return tabs


def cnf_sha(nvars, clauses):
    h = hashlib.sha256()
    h.update(f"p cnf {nvars} {len(clauses)}\n".encode())
    for c in clauses:
        h.update((" ".join(map(str, c)) + " 0\n").encode())
    return h.hexdigest()


ap = argparse.ArgumentParser()
ap.add_argument('results'); ap.add_argument('--rehash-limit', type=int, default=None)
a = ap.parse_args()
bad = 0
rehash = []
# 4-input
for fn in ('table.jsonl', 'table_hard.jsonl'):
    for l in open(os.path.join(a.results, fn)):
        r = json.loads(l)
        f = int(r['f'], 16)
        if r['opt'] and r['opt'] > 0:
            g = r['circuit']['gates']
            assert len(g) == r['opt']
            out = run_aig(g, 4)[-1] ^ (0xffff if r['circuit']['out_inv'] else 0)
            if out != f:
                bad += 1; print('circuit FAIL', r['f'])
        fp = [tuple(p) for p in fp4(f)[0]]
        for s in r['steps']:
            if s['status'] == 'UNSAT':
                rehash.append(('npn4', f, s['k'], fp, s['cnf_sha256']))
# 3-input 3-output
n33 = 0
for p in glob.glob(os.path.join(a.results, 'b33_*.jsonl')):
    for l in open(p):
        r = json.loads(l)
        n33 += 1
        targets = [int(x, 16) for x in r['targets']]
        if r['circuit'] and r['circuit']['gates']:
            tabs = run_aig(r['circuit']['gates'], 3)
            got = sorted(tabs[o] for o in r['circuit']['outs'])
            if got != sorted(targets) or len(r['circuit']['gates']) != r['opt']:
                bad += 1; print('circuit FAIL', r['index'])
        for s in r['steps']:
            if s['status'] == 'UNSAT':
                rehash.append(('b33', tuple(targets), s['k'], [tuple(q) for q in r['first_pairs']], s['cnf_sha256']))
print('circuits checked; failures:', bad, '; 3-input classes:', n33)
if a.rehash_limit is not None and a.rehash_limit < len(rehash):
    random.seed(1)
    rehash = random.sample(rehash, a.rehash_limit)
miss = 0
for kind, f, k, fp, h in rehash:
    if kind == 'npn4':
        nv, cl, _ = encode(f, 4, k, fp)
    else:
        nv, cl, _ = encode_multi(list(f), 3, k, fp)
    if cnf_sha(nv, cl) != h:
        miss += 1; print('CNF hash mismatch', kind, f, k)
print('CNF rebuilt:', len(rehash), '; hash mismatches:', miss)
sys.exit(1 if bad or miss else 0)
