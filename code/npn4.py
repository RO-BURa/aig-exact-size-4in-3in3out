#!/usr/bin/env python3
"""NPN classes of 4-input functions (input permutation, input negation, output negation).
Representative = smallest truth table in the class. Prints the classes as JSON:
[{"rep": int, "size": class size}, ...] and checks the count 222."""
import itertools, json, sys

n = 4
R = 1 << n


def transform(f, perm, neg):
    g = 0
    for t in range(R):
        u = 0
        for i in range(n):
            bit = ((t >> i) & 1) ^ ((neg >> i) & 1)
            u |= bit << perm[i]
        g |= ((f >> t) & 1) << u
    return g


def classes():
    seen = [False] * (1 << R)
    out = []
    perms = list(itertools.permutations(range(n)))
    mask = (1 << R) - 1
    for f in range(1 << R):
        if seen[f]:
            continue
        orbit = set()
        for p in perms:
            for neg in range(R):
                g = transform(f, p, neg)
                orbit.add(g)
                orbit.add(g ^ mask)
        for g in orbit:
            seen[g] = True
        out.append(dict(rep=min(orbit), size=len(orbit)))
    return out


if __name__ == '__main__':
    cl = classes()
    assert len(cl) == 222, len(cl)
    assert sum(c['size'] for c in cl) == 1 << R
    json.dump(cl, sys.stdout)
