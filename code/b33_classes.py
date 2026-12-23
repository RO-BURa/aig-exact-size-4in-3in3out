#!/usr/bin/env python3
"""Read the Cirbo AIG circuit database (aig_db.bin.xz, format of cirbo/circuits_db), simulate
every stored circuit, and group the 3-input functions with 3 distinct normalised outputs into
classes under input permutation, input negation, output permutation and output negation.

Truth tables here: 8-bit integers, bit t = value on row t, input x_v = bit v of t.
Output: JSON list of classes {rep: [t1,t2,t3], db_size, members, label_example}.
usage: b33_classes.py aig_db.bin.xz out.json
"""
import lzma, sys, json, itertools, collections

NAMES = {0: 'NOT', 1: 'AND', 2: 'OR', 3: 'NOR', 4: 'NAND', 5: 'XOR', 6: 'NXOR', 7: 'IFF',
         8: 'GEQ', 9: 'GT', 10: 'LEQ', 11: 'LT', 12: 'TRUE', 13: 'FALSE'}
ARITY = {0: 1, 7: 1, 12: 0, 13: 0}


def read_dict(st):
    def num(nb):
        return int.from_bytes(st.read(nb), 'big')
    d = {}
    for _ in range(num(8)):
        k = st.read(num(2)).decode()
        d[k] = st.read(num(2))
    assert st.read(1) == b''
    return d


class Bits:
    def __init__(self, b):
        self.b, self.p = b, 0

    def num(self, w):
        r = 0
        for i in range(w):
            r |= ((self.b[self.p >> 3] >> (self.p & 7)) & 1) << i
            self.p += 1
        return r


def decode(v):
    br = Bits(v)
    w = br.num(8)
    ni, no, nm = br.num(w), br.num(w), br.num(w)
    gates = []
    for _ in range(nm):
        t = br.num(4)
        gates.append((NAMES[t], [br.num(w) for _ in range(ARITY.get(t, 2))]))
    outs = [br.num(w) for _ in range(no)]
    return ni, gates, outs


def simulate(ni, gates, outs, mask):
    R = 1 << ni
    vals = [sum(((t >> (ni - 1 - v)) & 1) << t for t in range(R)) for v in range(ni)]  # x0 = MSB (cirbo row order)
    ops = {'AND': lambda a, b: a & b, 'OR': lambda a, b: a | b, 'NOR': lambda a, b: ~(a | b),
           'NAND': lambda a, b: ~(a & b), 'XOR': lambda a, b: a ^ b, 'NXOR': lambda a, b: ~(a ^ b),
           'GEQ': lambda a, b: a | ~b, 'GT': lambda a, b: a & ~b, 'LEQ': lambda a, b: ~a | b,
           'LT': lambda a, b: ~a & b}
    for name, o in gates:
        if name == 'NOT':
            vals.append(~vals[o[0]] & mask)
        elif name == 'IFF':
            vals.append(vals[o[0]])
        elif name == 'TRUE':
            vals.append(mask)
        elif name == 'FALSE':
            vals.append(0)
        else:
            vals.append(ops[name](vals[o[0]], vals[o[1]]) & mask)
    return [vals[o] for o in outs]


def to_rows_lsb(tt, n):
    """re-index a table whose row index has x0 as MSB into x0 = LSB"""
    R = 1 << n
    out = 0
    for t in range(R):
        rev = sum(((t >> i) & 1) << (n - 1 - i) for i in range(n))
        out |= ((tt >> t) & 1) << rev
    return out


def transform(f, perm, neg, n=3):
    g = 0
    for t in range(1 << n):
        u = 0
        for i in range(n):
            u |= (((t >> i) & 1) ^ ((neg >> i) & 1)) << perm[i]
        g |= ((f >> t) & 1) << u
    return g


def norm(f, mask):
    return f ^ mask if f & 1 else f


def canon(outs, n=3):
    mask = (1 << (1 << n)) - 1
    best = None
    for p in itertools.permutations(range(n)):
        for neg in range(1 << n):
            key = tuple(sorted(norm(transform(f, p, neg, n), mask) for f in outs))
            if best is None or key < best:
                best = key
    return best


if __name__ == '__main__':
    d = read_dict(lzma.open(sys.argv[1]))
    n, mask = 3, 0xff
    cls = {}
    bad = 0
    for label, v in d.items():
        ni, gates, outs = decode(v)
        if ni != 3 or len(outs) != 3:
            continue
        size = sum(1 for g in gates if g[0] not in ('NOT', 'IFF'))
        assert all(g[0] in ('AND', 'NOT') for g in gates), label
        tts = simulate(ni, gates, outs, mask)
        # check against the label (rows with x0 as MSB, row 0 first)
        lab = [int(s[::-1], 2) for s in label.split('_')]
        if lab != tts:
            bad += 1
            continue
        lsb = [norm(to_rows_lsb(t, n), mask) for t in tts]
        if len(set(lsb)) != 3 or any(t == 0 for t in lsb):
            continue
        key = canon(lsb)
        c = cls.setdefault(key, dict(rep=list(key), db_size=size, members=0, sizes=collections.Counter()))
        c['members'] += 1
        c['sizes'][size] += 1
        c['db_size'] = min(c['db_size'], size)
    print('label mismatches', bad, file=sys.stderr)
    out = []
    for c in cls.values():
        c['sizes'] = dict(c['sizes'])
        out.append(c)
    out.sort(key=lambda c: (c['db_size'], c['rep']))
    json.dump(out, open(sys.argv[2], 'w'))
    cnt = collections.Counter(c['db_size'] for c in out)
    print('classes', len(out), dict(sorted(cnt.items())), file=sys.stderr)
    print('functions', sum(c['members'] for c in out), file=sys.stderr)
