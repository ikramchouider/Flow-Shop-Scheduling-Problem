"""
FSP Instance Generator — with certified optimal solutions
=========================================================
Generates random Flow Shop Scheduling instances whose optimal solutions
are PROVABLY CORRECT — not just "best found within a time limit".

Optimality certificate
----------------------
The B&B function returns completed=True if and only if the while loop
exits because queue.empty() is True — meaning every node was either
expanded or pruned. There are no threads, no race conditions, and no
ambiguity: the only path to completed=True is through natural queue
exhaustion. The timeout is checked with a simple time.time() comparison
inside the loop, which aborts cleanly with completed=False if triggered.

Usage
-----
    python generate_instances.py --count 10 --jobs 20 --machines 5
                                 --timeout 60 --outdir ./data/generated --seed 42
"""

import argparse, math, os, time
import numpy as np, pandas as pd
from queue import PriorityQueue


# ── Core FSP functions ────────────────────────────────────────────────────────

def incremental_cost(mjm, seq):
    nb_j, nb_m = len(seq), mjm.shape[0]
    CT = np.zeros((nb_m, nb_j))
    CT[0, 0] = mjm[0][seq[0]]
    for i in range(1, nb_j):
        CT[0][i] = CT[0][i-1] + mjm[0][seq[i]]
    for i in range(1, nb_m):
        CT[i, 0] = CT[i-1, 0] + mjm[i][seq[0]]
        for j in range(1, nb_j):
            CT[i][j] = mjm[i][seq[j]] + max(CT[i-1][j], CT[i][j-1])
    return CT.T


def eval_lb2(seq, pt):
    n, m = pt.shape
    u = [j for j in range(n) if j not in seq]
    if not u:
        return incremental_cost(pt.T, seq)[-1, -1]
    LBt = max(np.sum(pt, axis=0))
    LB1 = np.sum(pt[:, 0]) + min(np.sum(pt[u][:, 1:], axis=1))
    lbs = [0] * (m - 1)
    if seq:
        CT = incremental_cost(pt.T, seq)
        for mc in range(1, m):
            sr = np.sum(pt[u][:, mc])
            mt = min(np.sum(pt[u][:, mc+1:], axis=1)) if mc != m-1 else 0
            lbs[mc-1] = CT[-1, mc] + sr + mt
    else:
        for mc in range(1, m):
            sr = np.sum(pt[u][:, mc])
            mt = min(np.sum(pt[u][:, mc+1:], axis=1)) if mc != m-1 else 0
            lbs[mc-1] = sr + mt
    return max([LBt, LB1] + lbs)


def neh(pt):
    ordered = np.argsort(pt.sum(axis=1))[::-1].tolist()
    J1, J2  = ordered[:2]
    seq = ([J1, J2] if eval_lb2([J1,J2],pt) <= eval_lb2([J2,J1],pt)
           else [J2, J1])
    for job in ordered[2:]:
        best_c, best_s = math.inf, None
        for pos in range(len(seq)+1):
            cand = seq[:pos] + [job] + seq[pos:]
            c    = eval_lb2(cand, pt)
            if c < best_c:
                best_c, best_s = c, cand
        seq = best_s
    return seq, eval_lb2(seq, pt)


# ── B&B with unambiguous optimality certificate ───────────────────────────────

class _Node:
    __slots__ = ('jobs', 'remaining', 'lb')
    def __init__(self, j, r, lb): self.jobs=j; self.remaining=r; self.lb=lb
    def __lt__(self, o): return self.lb < o.lb


def bnb_certified(pt, init_cost, init_sol, timeout):
    """
    BFS Branch & Bound with an unambiguous optimality certificate.

    The timeout is checked with time.time() inside the main loop.
    completed=True is returned if and only if the while loop exits
    because queue.empty() is True — i.e. every node was expanded or
    pruned. This is the only path to that return statement.
    There are no threads and no race conditions.

    init_sol is the NEH sequence used as the starting upper bound.
    It is stored as best_sol from the start so that if B&B finds no
    improving solution (the NEH solution is already optimal), the
    function still returns a valid sequence instead of None.

    Returns (solution, cost, nodes_visited, completed).
      completed=True  → solution is PROVEN OPTIMAL
      completed=False → timeout fired, solution discarded
    """
    n, _  = pt.shape
    queue = PriorityQueue()
    queue.put(_Node([], set(range(n)), 0))
    best_sol, best_cost = init_sol, init_cost   # NEH solution as fallback
    nodes   = 0
    deadline = time.time() + timeout

    while not queue.empty():
        # Timeout check — the ONLY way to exit without completing the queue
        if time.time() > deadline:
            return None, None, nodes, False   # unambiguous: not optimal

        node = queue.get()
        for job in sorted(node.remaining):
            cj = node.jobs + [job]
            cr = node.remaining - {job}
            lb = eval_lb2(cj, pt)
            if lb >= best_cost:
                continue
            if not cr and lb < best_cost:
                best_sol, best_cost = cj, lb
            elif lb < best_cost:
                queue.put(_Node(cj, cr, lb))
        nodes += 1

    # Reached here only if queue.empty() became True naturally
    # Every node was either expanded or pruned → PROVEN OPTIMAL
    return best_sol, best_cost, nodes, True


# ── Output helpers ────────────────────────────────────────────────────────────

def format_tai(n_jobs, n_machines, seed, ub, lb, pt, sol, opt):
    lines = [
        "number of jobs, number of machines, initial seed, "
        "upper bound and lower bound :",
        f"{'':>10}{n_jobs:>12}{n_machines:>12}{seed:>14}{int(ub):>12}{int(lb):>12}",
        "processing times :",
    ]
    for row in pt.T.astype(int):
        lines.append(" " + " ".join(f"{v:>3}" for v in row))
    lines += [
        "optimal sequence (1-indexed) :",
        " " + " ".join(str(j+1) for j in sol),
        "optimal makespan :",
        f" {int(opt)}",
        "certificate :",
        " B&B queue fully emptied — proven optimal",
    ]
    return "\n".join(lines)


def write_csv(path, pt):
    pd.DataFrame(pt.astype(int)).to_csv(path, header=False, index=False)


# ── Generator ─────────────────────────────────────────────────────────────────

def generate(count, n_jobs, n_machines, timeout, outdir, base_seed):
    os.makedirs(outdir, exist_ok=True)
    rng      = np.random.default_rng(base_seed)
    accepted = 0
    attempted = 0
    summary  = []

    print(f"\nFSP Instance Generator")
    print(f"  Target   : {count} instances  ({n_jobs} jobs × {n_machines} machines)")
    print(f"  Timeout  : {timeout}s per candidate")
    print(f"  Guarantee: PROVEN OPTIMAL — queue fully emptied, no threads")
    print(f"  Output   : {outdir}")
    print(f"  Seed     : {base_seed}\n")

    hdr = (f"{'#':>3}  {'Attempt':>7}  {'Seed':>12}  {'NEH UB':>7}  "
           f"{'LB root':>7}  {'Gap':>4}  {'Time':>7}  {'Nodes':>9}  Status")
    print(hdr)
    print("─" * len(hdr))

    while accepted < count:
        attempted += 1
        seed = int(rng.integers(0, 2**31))
        np.random.seed(seed)
        pt   = np.random.randint(1, 100, size=(n_jobs, n_machines)).astype(float)

        neh_seq, neh_cost = neh(pt)
        lb_root = eval_lb2([], pt)
        gap     = int(neh_cost) - int(lb_root)

        t0 = time.time()
        sol, cost, nodes, completed = bnb_certified(pt, neh_cost, neh_seq, timeout)
        elapsed = time.time() - t0

        if not completed:
            print(f"{'—':>3}  {attempted:>7}  {seed:>12}  {int(neh_cost):>7}  "
                  f"{int(lb_root):>7}  {gap:>4}  {elapsed:>6.1f}s  "
                  f"{nodes:>9,}  TIMEOUT")
            continue

        accepted += 1
        opt = int(cost)
        ub  = int(neh_cost)
        lb  = int(lb_root)

        print(f"{accepted:>3}  {attempted:>7}  {seed:>12}  {ub:>7}  "
              f"{lb:>7}  {gap:>4}  {elapsed:>6.1f}s  "
              f"{nodes:>9,}  ✓ PROVEN OPTIMAL  (Cmax={opt})")

        tai_path = os.path.join(outdir, f"gen_instance_{accepted:02d}.txt")
        csv_path = os.path.join(outdir, f"gen_instance_{accepted:02d}.csv")

        with open(tai_path, 'w') as f:
            f.write(format_tai(n_jobs, n_machines, seed, ub, lb, pt, sol, opt) + "\n")
        write_csv(csv_path, pt)

        summary.append({
            "Instance"      : f"gen_instance_{accepted:02d}",
            "Seed"          : seed,
            "Jobs"          : n_jobs,
            "Machines"      : n_machines,
            "NEH UB"        : ub,
            "LB2 root"      : lb,
            "Gap (UB-LB)"   : gap,
            "Optimal Cmax"  : opt,
            "Certified"     : "YES — queue fully emptied",
            "Nodes visited" : nodes,
            "B&B time (s)"  : round(elapsed, 4),
            "Sequence"      : " ".join(str(j+1) for j in sol),
        })

    summary_path = os.path.join(outdir, "generated_summary.csv")
    pd.DataFrame(summary).to_csv(summary_path, index=False)

    print("─" * len(hdr))
    print(f"Done. {accepted}/{attempted} accepted "
          f"({accepted/attempted*100:.0f}% acceptance rate).")
    print(f"All {accepted} solutions are PROVEN OPTIMAL.\n")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(
        description="Generate FSP instances with proven optimal solutions.")
    p.add_argument("--count",    type=int,   default=5)
    p.add_argument("--jobs",     type=int,   default=20)
    p.add_argument("--machines", type=int,   default=5)
    p.add_argument("--timeout",  type=float, default=60.0)
    p.add_argument("--outdir",   type=str,   default="./data/generated")
    p.add_argument("--seed",     type=int,   default=None)
    args = p.parse_args()
    generate(
        count      = args.count,
        n_jobs     = args.jobs,
        n_machines = args.machines,
        timeout    = args.timeout,
        outdir     = args.outdir,
        base_seed  = args.seed if args.seed else int(time.time()),
    )

if __name__ == "__main__":
    main()