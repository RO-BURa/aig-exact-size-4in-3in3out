> **선행 연구 안내 (2026-12-26 추가).** 이 저장소의 두 값은 Luiz Antonio Busnello 가 먼저 발표했습니다.
> 4입력 함수 0x1669, 0x166b 의 최소 AIG 크기 10 은 Zenodo doi:10.5281/zenodo.23329385 (2026-10-12),
> 3입력 3출력 7,433류의 최소 크기 검산과 두 류 개선은 Zenodo doi:10.5281/zenodo.23375519 (2026-10-14) 에
> 있습니다. 그쪽은 k = 9 증명 파일(수 GB)을 함께 올리지 않았고, DRAT 증명은 일부 호출과 표본에만 있습니다.
>
> 이 저장소는 그 결과를 모르고 진행한 독립 재현입니다. 값은 그쪽과 겹칩니다. 이 저장소에만 있는 것은
> 최적보다 작은 모든 k 에 대한 하한 전부의 DRAT 검사, 대칭 깨기 규칙 덕분에 25–40배 작은 증명
> (k = 9 에서 103 MB, 197 MB)과 그 파일의 배포, 건전성 논증 문서입니다.
>
> *Prior work.* Both results were published earlier by Luiz Antonio Busnello: opt(0x1669) =
> opt(0x166b) = 10 (Zenodo, doi:10.5281/zenodo.23329385, 2026-10-12) and the exact-synthesis audit of
> the 7,433 three-input three-output classes with two improved classes (Zenodo,
> doi:10.5281/zenodo.23375519, 2026-10-14). That work did not ship the k = 9 proof files and gives
> DRAT proofs only for some calls and a sample. This repository is an independent reproduction made
> without knowledge of that work; the values overlap. New here are DRAT checks of every lower bound,
> proofs 25-40 times smaller (103 MB and 197 MB at k = 9) that are actually distributed, and a
> written soundness argument.

# Exact AIG sizes of small Boolean functions: all 222 NPN classes of 4-input functions and all 3-input 3-output functions

Calculations and writing were done with the help of AI Assistant (2026-12-23). Korean version: [README.ko.md](README.ko.md).

Model: circuits of 2-input AND gates in which inversions are free on every edge and output (And-Inverter Graphs). Size = number of AND gates.

## Results

### 1. Four-input functions, 222 NPN classes (Krinkin, arXiv 2603.09379)

Version 1 of the paper left 2 classes (0x1669, 0x166b) open: "SAT timeout at k = 9, confirmed SAT at k = 10". The author's repository (github.com/krinkin/bounds) now states that both equal 10, but the DRAT proofs for k = 9 (4.8 GB and 3.9 GB) are given only by their hashes.

All 222 classes were recomputed here with an independent encoding.

| Item | Result |
|---|---|
| 0x1669, 0x166b | both **exactly 10**; every k = 1..9 is UNSAT (DRAT-checked), and 10-gate circuits were found and simulated |
| size of the k = 9 proofs | 0x1669: 103 MB (solve 164 s, check 195 s); 0x166b: 197 MB (380 s, 514 s) |
| all 222 classes | **all agree** with the author's table; every lower bound (every k below the optimum) is checked by drat-trim |
| distribution | 0:2, 1:1, 2:2, 3:7, 4:9, 5:24, 6:30, 7:61, 8:45, 9:37, 10:4 |

### 2. Three-input three-output functions (Cirbo database, arXiv 2412.14933; Simplifier, arXiv 2503.19103)

Table 2 of the Cirbo paper lists the AIG classes of sizes 9, 10 and 11 only as "≤9, ≤10, ≤11" (optimality not proven), and the Simplifier paper calls its size-11 circuit "presumably optimal", adding that checking all circuits of size 10 is infeasible in practice. Here all 333,375 functions with 3 inputs and 3 distinct non-constant outputs in Cirbo's published AIG database (`aig_db.bin.xz`) were grouped under input permutation, input negation, output permutation and output negation into **8,063 classes**, and the exact minimum size of **every class** was determined. Every lower bound is DRAT-checked; every circuit is checked on all rows of its truth table.

| Database size | Classes | Exact minimum size |
|---|---|---|
| 11 | 6 | 11 is optimal for 5; **1 improved to 10** |
| 10 | 223 | 10 is optimal for 221; 2 improved to 9 (one of them a genuine improvement) |
| 9 | 1,068 | 9 is optimal for 1,033; 35 improved to 8 |
| ≤ 8 | 6,766 | rechecked (differences explained below) |

**Two genuine improvements** (classes with no output equal to an input):
- outputs `0x18, 0x36, 0x96`: database 11 → **10** (optimal). 0x96 is the 3-variable XOR.
- outputs `0x16, 0x18, 0x34`: database 10 → **9** (optimal).

Truth tables: 8-bit integers, bit t is the value on row t, and input x_v reads bit v of t. Outputs are normalised to 0 on row 0 (output negation is free).

**Other differences.** All remaining differences (630 classes) are classes in which some output equals an input. Cirbo's SAT circuit search (`cirbo/synthesis/circuit_search.py`) requires every output to be computed at an internal gate, so an output equal to an input needs one or two extra AND gates there, while here it costs nothing. Re-solving these 630 classes with the rule "every output is an AND gate" gives exactly the database value for all 630, so they are a modelling difference, not an error in the database.

**Exact size distribution of the 7,433 classes with no output equal to an input:** 3:31, 4:167, 5:587, 6:1,310, 7:2,070, 8:2,007, 9:1,034, 10:222, 11:5. So the maximum AIG size among these classes is 11, attained by exactly 5 classes:
`0x16 0x18 0x6a`, `0x16 0x18 0x92`, `0x18 0x36 0x6a`, `0x18 0x36 0x6c`, `0x1e 0x6a 0xc6` (each k = 10 UNSAT proof 104–147 MB, about 3–4 minutes to solve).

## Method

- **Encoding** (`code/aig_enc.py`, `code/aig_enc_multi.py`): SAT formulation of a chain of normalised 2-input gates (AND, a∧¬b, ¬a∧b, OR). Five symmetry-breaking rules (every gate used, distinct gate functions, no re-application, co-lexicographic order, first gate fixed by the input symmetry of the target); their soundness is proved in `NOTES.md`, section 3.
- **Solving and checking**: CaDiCaL 3.1.1; each UNSAT answer's DRAT proof is checked at once by drat-trim (backward mode); each SAT answer is decoded and simulated on every row.
- **Meaning of the lower bound**: for optimum s, every k = 1, ..., s−1 is UNSAT. By the argument in NOTES.md, a circuit with at most s−1 gates would make one of these instances satisfiable, so this proves "no circuit with fewer than s gates".
- **NPN classes**: `code/npn4.py` recomputes the 222 classes from all 65,536 functions (representatives coincide with the author's table).
- **Cirbo database**: `code/b33_classes.py` reads the published format directly and simulates every stored circuit against its label (0 mismatches).

Compute: about 3 hours on 4 cores (shared with other jobs).

## Files

| Path | Contents |
|---|---|
| `NOTES.md` | model, encoding, soundness of the symmetry breaking |
| `CHECK.txt` | verification log |
| `code/` | encoders, solving scripts, class computation, result checks (`check_results.py`, `check_certs.py`), summary (`summarize.py`) |
| `results/table.jsonl`, `results/table_hard.jsonl` | 222 four-input classes: times per step, CNF and proof SHA-256, drat-trim result, optimal circuit |
| `results/b33_*.jsonl` | 8,063 three-input three-output classes: same fields |
| `results/npn4_opt_aig_independent.csv`, `results/b33_aig_opt.csv` | tables |
| `results/b33_improved.json` | every circuit smaller than the database's |
| `results/summary.txt` | totals |
| `data/npn4_classes.json`, `data/b33_classes.json` | class lists (representative, size, database size) |

**Proof certificates** are distributed separately because of their size (single files up to 233 MB):
`aig-exact-size-4in-3in3out-certs-npn4.zip` (k = 9 CNFs and xz-compressed DRAT proofs of the four size-10 four-input classes) and
`aig-exact-size-4in-3in3out-certs-b33.zip` (k = 10 proofs of the five size-11 classes, and every k for the two improved classes). Unzip them next to this folder to get `certs/`. All other proofs can be regenerated: the CNF of every step is rebuilt by `code/check_results.py` and compared with its recorded hash, and CaDiCaL then reproduces the proof.

## How to check

```
python3 code/check_results.py results     # simulate every circuit, rebuild every CNF and compare hashes
python3 code/check_certs.py .             # shipped certificates are the files that were checked
xz -dk certs/npn4/f1669_k9.drat.xz
drat-trim certs/npn4/f1669_k9.cnf certs/npn4/f1669_k9.drat     # s VERIFIED
```

To repeat the comparison with the author's table (`code/summarize.py`), put `data/npn4_opt_aig.csv` from github.com/krinkin/bounds into `data/krinkin-bounds-data/`.

## References

- Krinkin, A Simple Constructive Bound on Circuit Size Change Under Truth Table Perturbation, arXiv 2603.09379 (2026); data at github.com/krinkin/bounds.
- Cirbo: A New Tool for Boolean Circuit Analysis and Synthesis, arXiv 2412.14933 (AAAI 2025); github.com/SPbSAT/cirbo.
- Simplifier: A New Tool for Boolean Circuit Simplification, arXiv 2503.19103.
- Knuth, The Art of Computer Programming 4A, 7.1.2; Kojevnikov–Kulikov–Yaroslavtsev, Finding efficient circuits using SAT-solvers (SAT 2009); Haaswijk et al., SAT-based exact synthesis: encodings, topology families, and parallelism (IEEE TCAD 2020).
