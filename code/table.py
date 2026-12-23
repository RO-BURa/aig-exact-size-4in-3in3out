#!/usr/bin/env python3
"""Independent recomputation of the minimum AIG size of every NPN class of 4-input functions.

For each class representative f: k = 1, 2, ... until SAT. Every UNSAT step writes a DRAT
proof, which is checked at once with drat-trim; the SAT step's circuit is decoded and
simulated. One JSON line per class is appended to the results file.

usage: table.py npn4.json results.jsonl --workers 2 [--only HEX,HEX] [--skip HEX,HEX]
"""
import sys, os, json, subprocess, argparse, itertools, hashlib, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aig_enc import encode, write_cnf, decode, simulate

CADICAL = os.environ.get('CADICAL', '/tmp/w/cadical')
DRATTRIM = os.environ.get('DRATTRIM', '/tmp/w/drat-trim')
WORK = os.environ.get('WORK', '/tmp/w/table')


def perm_fn(f, p, n=4):
    g = 0
    for t in range(1 << n):
        u = sum(((t >> i) & 1) << p[i] for i in range(n))
        g |= ((f >> t) & 1) << u
    return g


def first_pairs(f, n=4):
    """colex-minimal representatives of the input pairs under the permutation stabiliser of f"""
    stab = [p for p in itertools.permutations(range(n)) if perm_fn(f, p, n) == f]
    pairs = [(j, l) for l in range(n) for j in range(l)]
    reps = set()
    for (j, l) in pairs:
        orb = []
        for p in stab:
            a, b = sorted((p[j], p[l]))
            orb.append((b, a))          # colex key
        b, a = min(orb)
        reps.add((a, b))
    return sorted(reps), len(stab)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def solve_class(f, kmax=11):
    n = 4
    fp, nstab = first_pairs(f)
    d = os.path.join(WORK, f"{f:04x}")
    os.makedirs(d, exist_ok=True)
    steps = []
    if f in (0,) or all(((f >> t) & 1) == (f & 1) for t in range(16)):
        return dict(f=f"0x{f:04x}", opt=0, steps=[], circuit=[])
    # projections (size 0)
    for v in range(n):
        proj = sum(((t >> v) & 1) << t for t in range(16))
        if f in (proj, proj ^ 0xffff):
            return dict(f=f"0x{f:04x}", opt=0, steps=[], circuit=[])
    for k in range(1, kmax + 1):
        nvars, cls, maps = encode(f, n, k, fp)
        cnf = os.path.join(d, f"k{k}.cnf")
        write_cnf(cnf, nvars, cls)
        proof = os.path.join(d, f"k{k}.drat")
        t0 = time.time()
        p = subprocess.run([CADICAL, '-q', cnf, proof], capture_output=True, text=True)
        dt = time.time() - t0
        st = [l for l in p.stdout.splitlines() if l.startswith('s ')][0]
        if 'UNSATISFIABLE' in st:
            t1 = time.time()
            q = subprocess.run([DRATTRIM, cnf, proof, '-t', '100000'], capture_output=True, text=True)
            ok = 's VERIFIED' in q.stdout
            steps.append(dict(k=k, status='UNSAT', sec=round(dt, 2), check_sec=round(time.time() - t1, 2),
                              drat_trim=ok, cnf_sha256=sha(cnf), drat_bytes=os.path.getsize(proof),
                              drat_sha256=sha(proof)))
            if not ok:
                return dict(f=f"0x{f:04x}", opt=None, error=f'drat-trim failed at k={k}', steps=steps)
            continue
        assert 'SATISFIABLE' in st
        model = set()
        for l in p.stdout.splitlines():
            if l.startswith('v '):
                model.update(int(z) for z in l[2:].split() if int(z) > 0)
        gates, inv = decode(model, f, n, k, maps)
        assert simulate(gates, n, inv) == f
        os.remove(proof)
        steps.append(dict(k=k, status='SAT', sec=round(dt, 2)))
        return dict(f=f"0x{f:04x}", opt=k, first_pairs=fp, stab=nstab, steps=steps,
                    circuit=dict(gates=gates, out_inv=inv))
    return dict(f=f"0x{f:04x}", opt=None, error='kmax', steps=steps)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('classes'); ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--only', default=None); ap.add_argument('--skip', default='')
    a = ap.parse_args()
    reps = [c['rep'] for c in json.load(open(a.classes))]
    if a.only:
        reps = [int(h, 16) for h in a.only.split(',')]
    skip = {int(h, 16) for h in a.skip.split(',') if h}
    done = set()
    if os.path.exists(a.out):
        for l in open(a.out):
            done.add(int(json.loads(l)['f'], 16))
    todo = [r for r in reps if r not in skip and r not in done]
    with ProcessPoolExecutor(a.workers) as ex, open(a.out, 'a') as out:
        for res in ex.map(solve_class, todo):
            out.write(json.dumps(res) + '\n'); out.flush()
            print(res['f'], res.get('opt'), [s['sec'] for s in res['steps']], flush=True)
