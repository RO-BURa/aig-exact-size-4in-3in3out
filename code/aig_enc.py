#!/usr/bin/env python3
"""CNF encoding of: "the 4-input function f has an AIG with exactly k AND gates"
(AND gates, inversions free), in the form of a Boolean chain of normal gates.

Conventions
  * truth table: integer with 2^n bits, bit t = f(row t); input x_v reads bit v of t.
  * every gate is normalised (value 0 on row 0). An AIG gate AND(a^p, b^q) with a free
    output inversion is exactly a 2-input gate whose normalised function is one of
    AND(a,b), a&~b, ~a&b, OR(a,b) (projections, constants and XOR are excluded).
  * the output is the last gate, complemented iff f(0) = 1.

Symmetry breaking (all valid for a minimum-size circuit; see NOTES.md, section 3):
  (S1) every gate except the last is used by a later gate;
  (S2) all gates compute distinct normalised functions, different from 0 and from the inputs;
  (S3) no "re-application": if gate g reads node a, no later gate reads both g and a;
  (S4) co-lexicographic order: if gate g+1 does not read gate g, then
       (l_g, j_g) <= (l_{g+1}, j_{g+1}) lexicographically (operands j < l);
  (S5, optional) input symmetry of f: --first-pair j,l fixes the operands of the first gate,
       or --first-pairs lists the allowed operand pairs of the first gate.

usage: aig_enc.py HEX k out.cnf [--n 4] [--first-pairs 0,1;1,2] [--no-sb]
"""
import sys, itertools, argparse


def encode(f, n, k, first_pairs=None, sb=True):
    R = 1 << n
    rows = list(range(1, R))           # row 0 is 0 for every normalised gate
    target = [((f >> t) & 1) ^ (f & 1) for t in range(R)]
    nv = [0]
    def new():
        nv[0] += 1
        return nv[0]
    clauses = []
    N = n + k
    def inval(v, t):
        return (t >> v) & 1
    # variables
    x = {}  # (node, t) -> var, gates only
    for g in range(n, N):
        for t in rows:
            x[g, t] = new()
    s = {}
    for g in range(n, N):
        for j in range(g):
            for l in range(j + 1, g):
                s[g, j, l] = new()
    fv = {}
    for g in range(n, N):
        for ab in (1, 2, 3):          # ab = 2*a + b; a = value of j, b = value of l
            fv[g, ab] = new()
    def pairs(g):
        return [(j, l) for j in range(g) for l in range(j + 1, g)]
    # exactly one operand pair per gate
    for g in range(n, N):
        P = [s[g, j, l] for (j, l) in pairs(g)]
        clauses.append(P)
        for a, b in itertools.combinations(P, 2):
            clauses.append([-a, -b])
    # gate types: forbid const0 (000), proj a (f(1,0)=f(1,1)=1,f(0,1)=0), proj b, xor
    for g in range(n, N):
        f1, f2, f3 = fv[g, 1], fv[g, 2], fv[g, 3]   # f(0,1), f(1,0), f(1,1)
        for bad in [(0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)]:
            clauses.append([(-v if bit else v) for v, bit in zip((f1, f2, f3), bad)])
    # semantics
    def lit_eq(node, t, val):
        """literal meaning value(node,t) == val, or True/False for inputs"""
        if node < n:
            return inval(node, t) == val
        return x[node, t] if val else -x[node, t]
    for g in range(n, N):
        for (j, l) in pairs(g):
            sv = s[g, j, l]
            for t in rows:
                for a in (0, 1):
                    for b in (0, 1):
                        cl = [-sv]
                        ok = True
                        for node, val in ((j, a), (l, b)):
                            L = lit_eq(node, t, val)
                            if L is True:
                                continue
                            if L is False:
                                ok = False
                                break
                            cl.append(-L)
                        if not ok:
                            continue
                        ab = 2 * a + b
                        if ab == 0:
                            clauses.append(cl + [-x[g, t]])
                        else:
                            clauses.append(cl + [-fv[g, ab], x[g, t]])
                            clauses.append(cl + [fv[g, ab], -x[g, t]])
    # output
    for t in rows:
        clauses.append([x[N - 1, t] if target[t] else -x[N - 1, t]])
    if sb:
        # S1: every gate except the last is used
        for g in range(n, N - 1):
            clauses.append([s[h, j, l] for h in range(g + 1, N) for (j, l) in pairs(h) if g in (j, l)])
        # S2: distinct normalised functions, != 0, != inputs
        def differ(vec_a, vec_b):
            """vec entries: var or python bool. clause: vectors differ somewhere"""
            cl = []
            for t in rows:
                a, b = vec_a[t], vec_b[t]
                if isinstance(a, bool) and isinstance(b, bool):
                    if a != b:
                        return None  # already differ
                    continue
                if isinstance(b, bool):
                    a, b = b, a
                if isinstance(a, bool):
                    cl.append(-b if a else b)
                    continue
                d = new()
                clauses.append([-d, a, b])
                clauses.append([-d, -a, -b])
                cl.append(d)
            return cl
        gvec = {g: {t: x[g, t] for t in rows} for g in range(n, N)}
        for g in range(n, N):
            clauses.append([x[g, t] for t in rows])        # not constant 0
            for v in range(n):
                cl = differ(gvec[g], {t: bool(inval(v, t)) for t in rows})
                if cl is not None:
                    clauses.append(cl)
            for h in range(g + 1, N):
                cl = differ(gvec[g], gvec[h])
                if cl is not None:
                    clauses.append(cl)
        # S3: no re-application
        for g in range(n, N):
            for (j, l) in pairs(g):
                for h in range(g + 1, N):
                    for a in (j, l):
                        clauses.append([-s[g, j, l], -s[h, a, g]])
        # S4: co-lexicographic order of independent consecutive gates
        for g in range(n, N - 1):
            h = g + 1
            for (j, l) in pairs(g):
                for (j2, l2) in pairs(h):
                    if l2 == g:
                        continue
                    if (l2, j2) < (l, j):
                        clauses.append([-s[g, j, l], -s[h, j2, l2]])
    if first_pairs is not None:
        clauses.append([s[n, j, l] for (j, l) in first_pairs])
    return nv[0], clauses, dict(x=x, s=s, f=fv)


def write_cnf(path, nvars, clauses):
    with open(path, 'w') as fh:
        fh.write(f"p cnf {nvars} {len(clauses)}\n")
        for c in clauses:
            fh.write(" ".join(map(str, c)) + " 0\n")


def decode(model, f, n, k, maps):
    """model: set of true vars. returns gate list [(j, l, (f01,f10,f11))] and out inversion"""
    gates = []
    for g in range(n, n + k):
        jl = [(j, l) for (gg, j, l), v in maps['s'].items() if gg == g and v in model]
        assert len(jl) == 1
        typ = tuple(int(maps['f'][g, ab] in model) for ab in (1, 2, 3))
        gates.append((jl[0][0], jl[0][1], typ))
    return gates, f & 1


def simulate(gates, n, out_inv):
    R = 1 << n
    mask = (1 << R) - 1
    vals = []
    for v in range(n):
        vals.append(sum(((t >> v) & 1) << t for t in range(R)))
    for (j, l, (f01, f10, f11)) in gates:
        a, b = vals[j], vals[l]
        r = 0
        if f01: r |= ~a & b
        if f10: r |= a & ~b
        if f11: r |= a & b
        vals.append(r & mask)
    out = vals[-1]
    return (out ^ mask) if out_inv else out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('hex'); ap.add_argument('k', type=int); ap.add_argument('out')
    ap.add_argument('--n', type=int, default=4)
    ap.add_argument('--first-pairs', default=None)
    ap.add_argument('--no-sb', action='store_true')
    a = ap.parse_args()
    fp = None
    if a.first_pairs:
        fp = [tuple(map(int, p.split(','))) for p in a.first_pairs.split(';')]
    nvars, cls, _ = encode(int(a.hex, 16), a.n, a.k, fp, not a.no_sb)
    write_cnf(a.out, nvars, cls)
    print(nvars, len(cls))
