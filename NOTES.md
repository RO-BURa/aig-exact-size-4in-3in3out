# Notes: minimum AND-gate count of small Boolean functions (AIG basis)

Written with the help of AI Assistant (calculations, code and text). Dates are 2026-12-23.

## 1. Model

An AIG computes with 2-input AND gates; inversions on any edge and on the outputs are free.
The size of a circuit is its number of AND gates. For a multi-output function all outputs are
read from the same circuit.

Truth tables are integers: bit `t` is the value on row `t`, and input `x_v` reads bit `v` of
`t` (x_0 is the least significant bit). This is the convention of the table of Krinkin.

**Normal chains.** Call a function normalised if its value on row 0 is 0. Every node of an
AIG can be replaced by its normalised version (complement it if needed and push the
complement into the readers). An AND gate `AND(a^p, b^q)` of two distinct nodes, seen as a
function of the normalised operands, has exactly one true row out of four; normalising it
gives one of

    AND  (a & b),   a & ~b,   ~a & b,   OR (a | b).

So an AIG with k gates for f is the same as a chain of k gates of these four types computing
the normalised f (the output is complemented iff f(row 0) = 1). A gate that reads the same
node twice computes a literal or a constant and never occurs in a minimum circuit.

## 2. The CNF (code/aig_enc.py, code/aig_enc_multi.py)

For gate g: one-hot operand selection `s[g,j,l]` (j < l < g), three type bits
`f(0,1), f(1,0), f(1,1)` with the four forbidden patterns (0, a, b, XOR), and a value
variable for each row 1..2^n-1 (row 0 is always 0). The usual clauses tie the value of g on
each row to its operands and type. Single output: the last gate equals the normalised target
on every row. Several outputs: output o selects one gate (one-hot), which must equal target o.

## 3. Symmetry breaking and why it is sound

Fix a non-trivial target (not 0, not an input, for every output) and let s be its minimum
size. We show that some circuit of size s satisfies all of (S1)-(S5). Therefore, if the
instance "exactly k gates + (S1)-(S5)" is UNSAT for every k = 1, ..., s'-1, no circuit with
fewer than s' gates exists. This is exactly what the scripts check (every k below the
optimum, each with a checked DRAT proof).

Let C be a circuit of size s for the target.

**(S1) every gate is read by a later gate or is an output.** Otherwise delete it: smaller.
In the single-output case the output gate is then the only sink, hence last in any
topological order; in the multi-output case the last gate is a sink, hence an output.

**(S2) every gate's normalised function differs from 0, from every input and from every
other gate.** Suppose some gate violates this. Turn every violating gate into an "alias" of
the earlier node (or the constant 0) it equals and delete it, redirecting its readers. A
reader of the constant 0 computes, by the four gate types, 0 or (the normalised) other
operand, so it becomes an alias too; repeat. At least one gate disappears. An output that
became an alias of an input or of 0 would make the target trivial; otherwise the output is
read from the gate it aliases. The result is smaller than s: contradiction.

**(S3) no re-application: if g reads node a, no later gate reads both g and a.** Among the
circuits of size s (all satisfy S1, S2) take one minimising
Φ = Σ over gates of (level(op1) + level(op2)), where inputs have level 0 and a gate has level
1 + max of its operands. Suppose gate m reads (a, g) and g reads (a, b). Then m computes
φ(a, b) = h(g(a, b), a) for normal types h, g, and φ is normalised.
- φ is not XOR: for fixed a, b ↦ a ⊕ b is a bijection, so b ↦ g(a, b) must be one-to-one
  for both values of a, i.e. g has exactly two true rows; the four types have one or three.
- φ is not 0, a or b: then m would duplicate a node or 0, against (S2).
- Hence φ is one of the four types. Rewire m to read (a, b) with type φ: same function at
  every node, same size, and Φ strictly decreases (level(b) < level(g); other levels can only
  go down). If g is now unread and not an output, delete it: size s - 1, contradiction.
  Otherwise the new circuit still satisfies (S1), (S2) and has smaller Φ: contradiction.

**(S4) co-lexicographic order and (S5) first gate.** (S1)-(S3) are properties of the DAG
and do not depend on the order of the gates or on a relabelling of the inputs. Let G be the
group of input permutations π that keep the target (single output: f∘π = f; several outputs:
the set of normalised output functions is kept, outputs being chosen freely). Let P be the set
of operand pairs of the gates that read two inputs, and choose π in G that makes
min π(P) smallest in the co-lexicographic key (l, j). Relabel the inputs by π, then order
the gates greedily: repeatedly place, among the gates whose operands are already placed, one
with the smallest key (l, j) in the current numbering. If gate i+1 does not read gate i, it
was available when gate i was placed, so key(i) ≤ key(i+1): this is (S4). The first gate
placed is the input-only gate with the smallest key, i.e. min π(P), and by the choice of π no
element of G maps it to a smaller key: it is the co-lexicographic minimum of its G-orbit of
pairs. (S5) allows exactly these orbit minima as the first pair (`first_pairs` in the code).

## 4. Checking

- Every SAT answer is decoded and simulated on all rows (assert in the code).
- Every UNSAT answer has a DRAT proof from CaDiCaL 3.1.1, checked by drat-trim (backward
  mode) right after it is produced. CNF and proof SHA-256 values are in the results files.
- The NPN classes are recomputed from scratch (code/npn4.py: 222 classes; the
  representatives coincide with those in Krinkin's table).
