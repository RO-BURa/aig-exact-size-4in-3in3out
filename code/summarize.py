#!/usr/bin/env python3
"""Collect the result files into CSV tables and a short summary.

usage: summarize.py RESULTS_DIR OUT_DIR
  RESULTS_DIR holds table.jsonl, table_hard.jsonl (4-input) and b33_*.jsonl (3-input 3-output)
  OUT_DIR gets npn4_opt_aig_independent.csv, b33_aig_opt.csv, b33_improved.json, summary.txt
"""
import sys, os, json, glob, csv, collections

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
lines = []

# 4-input
res4 = []
for fn in ('table.jsonl', 'table_hard.jsonl'):
    p = os.path.join(src, fn)
    if os.path.exists(p):
        res4 += [json.loads(l) for l in open(p)]
kr = {}
krp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'krinkin-bounds-data', 'npn4_opt_aig.csv')
if os.path.exists(krp):
    kr = {int(r['npn_rep_dec']): int(r['opt_aig']) for r in csv.DictReader(open(krp))}
with open(os.path.join(dst, 'npn4_opt_aig_independent.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['npn_rep_hex', 'opt_aig', 'lower_bound_drat_checked', 'krinkin_table', 'circuit'])
    for r in sorted(res4, key=lambda r: int(r['f'], 16)):
        ok = all(s['drat_trim'] for s in r['steps'] if s['status'] == 'UNSAT')
        f = int(r['f'], 16)
        w.writerow([r['f'], r['opt'], ok, kr.get(f, ''), json.dumps(r.get('circuit'))])
mism = [r['f'] for r in res4 if kr and kr.get(int(r['f'], 16)) != r['opt']]
lines.append(f"4-input NPN classes done: {len(res4)} of 222; mismatches with Krinkin's table: {mism}")
lines.append("  distribution: " + str(sorted(collections.Counter(r['opt'] for r in res4).items())))
lines.append("  every lower bound DRAT-checked: " +
             str(all(all(s['drat_trim'] for s in r['steps'] if s['status'] == 'UNSAT') for r in res4)))

# 3-input 3-output
res = []
for p in sorted(glob.glob(os.path.join(src, 'b33_*.jsonl'))):
    res += [json.loads(l) for l in open(p)]
res.sort(key=lambda r: r['index'])
with open(os.path.join(dst, 'b33_aig_opt.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['class_index', 'outputs_hex', 'cirbo_db_size', 'opt_aig', 'lower_bound_drat_checked', 'improved'])
    for r in res:
        w.writerow([r['index'], ' '.join(r['rep']), r['db_size'], r['opt'], r['lower_bound_certified'], r['improved']])
imp = [r for r in res if r['improved']]
# outputs equal to an input cost 0 here; the Cirbo database circuits spend one AND gate on each
nproj = {r['index']: len(r['rep']) - len(r['targets']) for r in res}
clean = [r for r in res if nproj[r['index']] == 0]
withp = [r for r in res if nproj[r['index']] > 0]
lines.append(f"  classes with no output equal to an input: {len(clean)}; improved: "
             + str([(r['index'], r['rep'], r['db_size'], r['opt']) for r in clean if r['improved']]))
lines.append(f"  classes with an output equal to an input: {len(withp)}; "
             f"opt == db_size - (number of such outputs) for "
             f"{sum(1 for r in withp if r['opt'] == r['db_size'] - nproj[r['index']])}; exceptions: "
             + str([(r['index'], r['rep'], r['db_size'], r['opt']) for r in withp
                    if r['opt'] != r['db_size'] - nproj[r['index']]]))
json.dump([{k: r[k] for k in ('index', 'rep', 'targets', 'db_size', 'opt', 'circuit')} for r in imp],
          open(os.path.join(dst, 'b33_improved.json'), 'w'), indent=1)
lines.append(f"3-input 3-output classes done: {len(res)}")
by = collections.defaultdict(collections.Counter)
for r in res:
    by[r['db_size']][r['opt']] += 1
for s in sorted(by):
    lines.append(f"  database size {s}: {sum(by[s].values())} classes -> exact sizes {dict(sorted(by[s].items()))}")
lines.append("  every lower bound DRAT-checked: " + str(all(r['lower_bound_certified'] for r in res)))
lines.append(f"  improved over the database: {len(imp)} classes")
open(os.path.join(dst, 'summary.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
