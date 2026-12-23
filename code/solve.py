#!/usr/bin/env python3
"""Find the minimum AIG size of a 4-input function with CaDiCaL.

usage: solve.py HEX [--kmin K] [--kmax K] [--first-pairs ...] [--proof-dir DIR] [--tmp DIR]
For each k from kmin upward: encode, solve. SAT -> decode, simulate, print circuit, stop.
UNSAT -> if --proof-dir given, the DRAT proof is written there (binary DRAT).
"""
import sys, os, subprocess, argparse, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aig_enc import encode, write_cnf, decode, simulate

CADICAL = os.environ.get('CADICAL', '/tmp/w/cadical')


def run(f, k, first_pairs, tmp, proof=None, n=4, extra=()):
    nvars, cls, maps = encode(f, n, k, first_pairs)
    cnf = os.path.join(tmp, f"f{f:04x}_k{k}.cnf")
    write_cnf(cnf, nvars, cls)
    cmd = [CADICAL, '-q', cnf] + list(extra)
    if proof:
        cmd.append(proof)
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    out = p.stdout.splitlines()
    status = [l for l in out if l.startswith('s ')]
    st = status[0] if status else 's ?'
    if 'UNSATISFIABLE' in st:
        return 'UNSAT', dt, None, cnf
    if 'SATISFIABLE' in st:
        model = set()
        for l in out:
            if l.startswith('v '):
                model.update(int(z) for z in l[2:].split() if int(z) > 0)
        gates, inv = decode(model, f, n, k, maps)
        assert simulate(gates, n, inv) == f, "decoded circuit does not compute f"
        return 'SAT', dt, gates, cnf
    return 'UNKNOWN', dt, p.stdout[-500:] + p.stderr[-500:], cnf


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('hex'); ap.add_argument('--kmin', type=int, default=1)
    ap.add_argument('--kmax', type=int, default=12)
    ap.add_argument('--first-pairs', default=None)
    ap.add_argument('--proof-dir', default=None)
    ap.add_argument('--tmp', default='/tmp/w/cnf')
    ap.add_argument('--keep-cnf', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.tmp, exist_ok=True)
    f = int(a.hex, 16)
    fp = None
    if a.first_pairs:
        fp = [tuple(map(int, p.split(','))) for p in a.first_pairs.split(';')]
    for k in range(a.kmin, a.kmax + 1):
        proof = None
        if a.proof_dir:
            os.makedirs(a.proof_dir, exist_ok=True)
            proof = os.path.join(a.proof_dir, f"f{f:04x}_k{k}.drat")
        st, dt, info, cnf = run(f, k, fp, a.tmp, proof)
        print(json.dumps(dict(f=f"0x{f:04x}", k=k, status=st, sec=round(dt, 2),
                              gates=info if st == 'SAT' else None)), flush=True)
        if st != 'UNSAT' and proof and os.path.exists(proof):
            os.remove(proof)
        if not a.keep_cnf and st != 'UNSAT':
            os.remove(cnf)
        if st == 'SAT':
            break
        if st != 'UNSAT':
            sys.exit(2)
