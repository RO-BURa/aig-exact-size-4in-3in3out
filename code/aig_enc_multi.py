#!/usr/bin/env python3
"""CNF encoding of: "the multi-output function (f_1, ..., f_m) of n inputs has an AIG with
exactly k AND gates" (inversions free). Same gate model and symmetry breaking as aig_enc.py,
with these changes for several outputs:
  * every target is normalised (value 0 on row 0); targets that are 0 or an input are
    dropped before encoding (they cost no gate);
  * each output o selects one gate (variable u[o][g]); outputs are distinct functions, so
    distinct gates;
  * (S1) every gate is read by a later gate or is selected as an output;
  * the last gate is an output (else it would be unused).
(S2)-(S4) are as in aig_enc.py, and their validity argument is unchanged (NOTES.md, sec. 3).
(S5) optional allowed operand pairs of the first gate (input symmetry of the target set).
"""
import itertools


def encode_multi(targets, n, k, first_pairs=None):
    R = 1 << n
    rows = list(range(1, R))
    nv = [0]
    def new():
        nv[0] += 1
        return nv[0]
    clauses = []
    N = n + k
    def inval(v, t):
        return (t >> v) & 1
    for f in targets:
        assert f & 1 == 0
    x = {(g, t): new() for g in range(n, N) for t in rows}
    def pairs(g):
        return [(j, l) for j in range(g) for l in range(j + 1, g)]
    s = {(g, j, l): new() for g in range(n, N) for (j, l) in pairs(g)}
    fv = {(g, ab): new() for g in range(n, N) for ab in (1, 2, 3)}
    u = {(o, g): new() for o in range(len(targets)) for g in range(n, N)}
    for g in range(n, N):
        P = [s[g, j, l] for (j, l) in pairs(g)]
        clauses.append(P)
        for a, b in itertools.combinations(P, 2):
            clauses.append([-a, -b])
        f1, f2, f3 = fv[g, 1], fv[g, 2], fv[g, 3]
        for bad in [(0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)]:
            clauses.append([(-v if bit else v) for v, bit in zip((f1, f2, f3), bad)])
    def lit_eq(node, t, val):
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
    # outputs
    for o, f in enumerate(targets):
        U = [u[o, g] for g in range(n, N)]
        clauses.append(U)
        for a, b in itertools.combinations(U, 2):
            clauses.append([-a, -b])
        for g in range(n, N):
            for t in rows:
                clauses.append([-u[o, g], x[g, t] if (f >> t) & 1 else -x[g, t]])
    clauses.append([u[o, N - 1] for o in range(len(targets))])     # last gate is an output
    # S1
    for g in range(n, N - 1):
        clauses.append([s[h, j, l] for h in range(g + 1, N) for (j, l) in pairs(h) if g in (j, l)]
                       + [u[o, g] for o in range(len(targets))])
    # S2
    def differ(va, vb):
        cl = []
        for t in rows:
            a, b = va[t], vb[t]
            if isinstance(a, bool) and isinstance(b, bool):
                if a != b:
                    return None
                continue
            if isinstance(b, bool):
                a, b = b, a
            if isinstance(a, bool):
                cl.append(-b if a else b)
                continue
            d = new()
            clauses.append([-d, a, b]); clauses.append([-d, -a, -b])
            cl.append(d)
        return cl
    gvec = {g: {t: x[g, t] for t in rows} for g in range(n, N)}
    for g in range(n, N):
        clauses.append([x[g, t] for t in rows])
        for v in range(n):
            cl = differ(gvec[g], {t: bool(inval(v, t)) for t in rows})
            if cl is not None:
                clauses.append(cl)
        for h in range(g + 1, N):
            cl = differ(gvec[g], gvec[h])
            if cl is not None:
                clauses.append(cl)
    # S3
    for g in range(n, N):
        for (j, l) in pairs(g):
            for h in range(g + 1, N):
                for a in (j, l):
                    clauses.append([-s[g, j, l], -s[h, a, g]])
    # S4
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
    return nv[0], clauses, dict(x=x, s=s, f=fv, u=u)


def decode_multi(model, n, k, m, maps):
    gates = []
    for g in range(n, n + k):
        jl = [(j, l) for (gg, j, l), v in maps['s'].items() if gg == g and v in model]
        typ = tuple(int(maps['f'][g, ab] in model) for ab in (1, 2, 3))
        gates.append((jl[0][0], jl[0][1], typ))
    outs = [[g for g in range(n, n + k) if maps['u'][o, g] in model][0] for o in range(m)]
    return gates, outs


def simulate_all(gates, n):
    R = 1 << n
    mask = (1 << R) - 1
    vals = [sum(((t >> v) & 1) << t for t in range(R)) for v in range(n)]
    for (j, l, (f01, f10, f11)) in gates:
        a, b = vals[j], vals[l]
        r = 0
        if f01: r |= ~a & b
        if f10: r |= a & ~b
        if f11: r |= a & b
        vals.append(r & mask)
    return vals
