#!/usr/bin/env python3
"""Exact AIG size of 3-input functions with 3 outputs (classes from b33_classes.py).

For a class with database size s, solve k = s-1 first (the step that decides optimality),
then k = s-2, ..., 1 (all must be UNSAT for "minimum = s"). If some k < s is SAT, the
smaller circuit is decoded, simulated and reported (an improvement over the database).
Every UNSAT step writes a DRAT proof that is checked with drat-trim at once.

usage: b33_run.py b33.json results.jsonl --min-size 11 [--workers 2] [--only-index i,j]
"""
import sys, os, json, subprocess, argparse, itertools, hashlib, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aig_enc_multi import encode_multi, decode_multi, simulate_all
from aig_enc import write_cnf

CADICAL = os.environ.get('CADICAL', '/tmp/w/cadical')
DRATTRIM = os.environ.get('DRATTRIM', '/tmp/w/drat-trim')
WORK = os.environ.get('WORK', '/tmp/w/b33')
KEEP = os.environ.get('KEEP_PROOFS', '1') == '1'
N = 3
MASK = 0xff


def transform(f, perm, n=N):
    g = 0
    for t in range(1 << n):
        u = sum(((t >> i) & 1) << perm[i] for i in range(n))
        g |= ((f >> t) & 1) << u
    return g


def norm(f):
    return f ^ MASK if f & 1 else f


def first_pairs(targets):
    key = sorted(targets)
    stab = [p for p in itertools.permutations(range(N))
            if sorted(norm(transform(f, p)) for f in targets) == key]
    reps = set()
    for (j, l) in [(j, l) for l in range(N) for j in range(l)]:
        orb = [tuple(sorted((p[j], p[l]), reverse=True)) for p in stab]   # colex key (l, j)
        b, a = min(orb)
        reps.add((a, b))
    return sorted(reps), len(stab)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def solve_k(targets, k, d, fp):
    nvars, cls, maps = encode_multi(targets, N, k, fp)
    cnf = os.path.join(d, f"k{k}.cnf")
    write_cnf(cnf, nvars, cls)
    proof = os.path.join(d, f"k{k}.drat")
    t0 = time.time()
    p = subprocess.run([CADICAL, '-q', cnf, proof], capture_output=True, text=True)
    dt = time.time() - t0
    st = [l for l in p.stdout.splitlines() if l.startswith('s ')][0]
    if 'UNSATISFIABLE' in st:
        t1 = time.time()
        q = subprocess.run([DRATTRIM, cnf, proof, '-t', '200000'], capture_output=True, text=True)
        rec = dict(k=k, status='UNSAT', sec=round(dt, 2), check_sec=round(time.time() - t1, 2),
                   drat_trim='s VERIFIED' in q.stdout, cnf_sha256=sha(cnf),
                   drat_bytes=os.path.getsize(proof), drat_sha256=sha(proof))
        if not KEEP:
            os.remove(proof)
        return rec, None
    model = set()
    for l in p.stdout.splitlines():
        if l.startswith('v '):
            model.update(int(z) for z in l[2:].split() if int(z) > 0)
    gates, outs = decode_multi(model, N, k, len(targets), maps)
    vals = simulate_all(gates, N)
    assert [vals[o] for o in outs] == list(targets)
    os.remove(proof)
    return dict(k=k, status='SAT', sec=round(dt, 2)), dict(gates=gates, outs=outs)


def solve_class(item):
    idx, c = item
    rep = c['rep']
    # drop outputs that cost nothing (inputs); constants were excluded when classes were built
    proj = {sum(((t >> v) & 1) << t for t in range(1 << N)) for v in range(N)}
    targets = [f for f in rep if f not in proj]
    if not targets:     # every output is an input: no gate needed
        return dict(index=idx, rep=[f"0x{f:02x}" for f in rep], targets=[], db_size=c['db_size'], opt=0,
                    improved=c['db_size'] > 0, lower_bound_certified=True, first_pairs=[], stab=None,
                    steps=[], circuit=dict(gates=[], outs=[]))
    fp, nstab = first_pairs(targets)
    d = os.path.join(WORK, f"c{idx:04d}")
    os.makedirs(d, exist_ok=True)
    s = c['db_size']
    steps, best = [], None
    k = s - 1
    while k >= 1:
        rec, circ = solve_k(targets, k, d, fp)
        steps.append(rec)
        if rec['status'] == 'SAT':
            best = (k, circ)
            k -= 1
            continue
        if not rec['drat_trim']:
            break
        k -= 1
    opt = best[0] if best else s
    lower_ok = all(r['status'] == 'UNSAT' and r['drat_trim'] for r in steps if r['k'] < opt)
    return dict(index=idx, rep=[f"0x{f:02x}" for f in rep], targets=[f"0x{f:02x}" for f in targets],
                db_size=s, opt=opt, improved=best is not None, lower_bound_certified=lower_ok,
                first_pairs=fp, stab=nstab, steps=steps, circuit=best[1] if best else None)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('classes'); ap.add_argument('out')
    ap.add_argument('--min-size', type=int, default=11)
    ap.add_argument('--max-size', type=int, default=99)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--only-index', default=None)
    a = ap.parse_args()
    cl = json.load(open(a.classes))
    items = [(i, c) for i, c in enumerate(cl) if a.min_size <= c['db_size'] <= a.max_size]
    if a.only_index:
        want = {int(z) for z in a.only_index.split(',')}
        items = [(i, c) for i, c in items if i in want]
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)['index'] for l in open(a.out)}
    items = [it for it in items if it[0] not in done]
    with ProcessPoolExecutor(a.workers) as ex, open(a.out, 'a') as out:
        for res in ex.map(solve_class, items):
            out.write(json.dumps(res) + '\n'); out.flush()
            print(res['index'], res['rep'], res['db_size'], '->', res['opt'], res['lower_bound_certified'],
                  [(r['k'], r['status'][0], r['sec']) for r in res['steps']], flush=True)
