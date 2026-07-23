# Neighborhood Metaheuristics for the Flow Shop Problem
## Phase 1 — Single-Solution Methods

> **Research Question:** How do the choice of initial solution and the neighborhood exploration strategy influence the performance of metaheuristics?  
> **Objective:** Identify the best (Algorithm + Configuration) pair for solving the Flow Shop Scheduling Problem (FSP).

---

## Table of Contents

1. [Study Objectives](#1-study-objectives)
2. [The Flow Shop Problem](#2-the-flow-shop-problem)
3. [Construction Heuristics — Initial Solution Generators](#3-construction-heuristics--initial-solution-generators)
4. [Move Engines — Neighborhood Structures](#4-move-engines--neighborhood-structures)
5. [Exploration Strategies — Variant C and Variant D](#5-exploration-strategies--variant-c-and-variant-d)
6. [Metaheuristics Implementation](#6-metaheuristics-implementation)
7. [Experimental Protocol](#7-experimental-protocol)
8. [Benchmark Methodology](#8-benchmark-methodology)
9. [Results Analysis & Synthesis](#9-results-analysis--synthesis)
10. [Notebook Structure](#10-notebook-structure)

---

## 1. Study Objectives

The Flow Shop Problem is an NP-hard combinatorial optimization problem. Exact methods become computationally intractable for instances beyond ~15 jobs. This study evaluates **single-solution metaheuristics** — algorithms that iteratively improve one candidate solution — across a controlled factorial experiment.

Each algorithm is tested under **8 configurations**:

$$2\ (S_0) \times 2\ (\text{Engine}) \times 2\ (\text{Strategy}) = 8\ \text{combinations per algorithm}$$

Across all 4 algorithms, this gives **32 total configurations** per benchmark instance.

---

## 2. The Flow Shop Problem

**Setting:** $n$ jobs must be processed on $m$ machines in the same order. Job $j$ requires processing time $p_{ij}$ on machine $i$.

**Objective:** Find a job permutation $\sigma$ that minimizes the **makespan** $C_{\max}$ — the time at which all jobs complete on the last machine.

$$C_{\max}(\sigma) = C[\sigma(n)][m]$$

computed via the recurrence:

$$C[i][j] = p_{\sigma(i),j} + \max(C[i-1][j],\ C[i][j-1])$$

**Quality metric — GAP (%):**

$$\text{GAP}(\%) = \frac{C_{\max} - \text{LB}}{\text{LB}} \times 100$$

where LB is a known lower bound (Taillard) or the machine-load bound (VRF). A GAP of 0% means the theoretical optimum is reached.

---

## 3. Construction Heuristics — Initial Solution Generators

Construction heuristics build a complete solution from scratch before any metaheuristic improvement begins. The quality of this **initial solution** $S_0$ directly affects where the search starts and can influence the final result.

We compare two generators of contrasting quality to measure how well each metaheuristic can **recover from a poor start**.

---

### 3.1 NEH — Nawaz, Enscore & Ham (1983)

**Category:** High-quality initial solution (reference baseline).

**Principle:** NEH is a greedy constructive heuristic. It builds the sequence job-by-job, always inserting the next candidate into the position that minimizes $C_{\max}$ at that step.

**Algorithm:**
1. Sort all jobs in **descending order of total processing time** $\sum_{i=1}^{m} p_{ij}$. Jobs that keep machines busy the longest are scheduled first.
2. Initialize with the first job.
3. For each subsequent job (in sorted order), try **all possible insertion positions** in the current partial sequence. Keep the position that yields the lowest $C_{\max}$.

**Complexity:** $O(n^2 \times m)$ — quadratic in the number of jobs, linear in machines.

**Why it works:** By front-loading the heaviest jobs, NEH naturally creates schedules where machines are rarely idle in the early stages, which tends to compress the makespan. It consistently produces solutions within a few percent of the optimum on standard benchmarks.

**Role in this study:** NEH provides a **strong starting point**. If a metaheuristic starting from NEH fails to improve significantly, it indicates the algorithm (or its configuration) is not effective at escaping local optima.

---

### 3.2 CDS — Campbell, Dudek & Smith (1970)

**Category:** Medium-quality initial solution (recovery test).

**Principle:** CDS decomposes the $m$-machine problem into $m-1$ fictitious **two-machine sub-problems**, solves each optimally using Johnson's algorithm, and returns the best resulting schedule.

**Algorithm:**
1. For $k = 1, 2, \ldots, m-1$, construct a fictitious two-machine instance:
   - Machine 1 (artificial): $M_1^{(k)} = \sum_{i=1}^{k} p_{ij}$ (sum of first $k$ machines)
   - Machine 2 (artificial): $M_2^{(k)} = \sum_{i=m-k+1}^{m} p_{ij}$ (sum of last $k$ machines)
2. Apply **Johnson's algorithm** to each two-machine instance to get an optimal sequence.
3. Evaluate all $m-1$ sequences on the **original** $m$-machine problem. Return the best.

**Johnson's algorithm** (for 2 machines): Jobs where $p_{j1} \leq p_{j2}$ go first (sorted by $p_{j1}$ ascending); jobs where $p_{j1} > p_{j2}$ go last (sorted by $p_{j2}$ descending). This gives the provably optimal 2-machine schedule.

**Complexity:** $O(m \times n \log n)$ — much faster than NEH but lower solution quality.

**Role in this study:** CDS provides a **weaker starting point** of average quality. Testing metaheuristics from CDS reveals whether they can **climb out of a mediocre solution** and reach the same quality level as when starting from NEH. A small NEH–CDS gap in final results indicates the algorithm is robust to initialization; a large gap indicates sensitivity.

---

## 4. Move Engines — Neighborhood Structures

A **move engine** (or neighborhood operator) defines how a current solution is transformed into a neighboring solution. The choice of move engine fundamentally shapes the **landscape** the metaheuristic explores.

At each step, a move engine generates a set of candidate neighbors $\mathcal{N}(s)$ from the current solution $s$.

---

### 4.1 Insertion

**Move definition:** Remove job $j$ from position $i$ and reinsert it at position $k \neq i$.

**Neighborhood size:** $|\mathcal{N}(s)| = n(n-1)$ — for $n$ jobs there are $n$ choices of which job to move and $n-1$ valid reinsertion positions.

**Why it suits the FSP:** Insertion moves correspond directly to the kind of decision a scheduler makes — "what if I process this job earlier/later?" Because reinsertion can move a job across long stretches of the sequence, the neighborhood covers a **wide range of structural changes**. This is particularly powerful for the FSP where bottleneck jobs often need to be relocated significantly from their initial position.

The insertion engine is used in two modes:
- **`ls_insert_C` (Best Improvement):** Try all $n(n-1)$ pairs, apply the single best.
- **`ls_insert_D` (First Improvement):** Scan pairs in random order, apply the first improving move found.

---

### 4.2 2-OPT

**Move definition:** Select two indices $i < j$ and **reverse the sub-sequence** between positions $i$ and $j$.

For a sequence $[\ldots, a, b, c, d, e, \ldots]$ with $i$ pointing to $b$ and $j$ pointing to $d$, the move produces $[\ldots, a, d, c, b, e, \ldots]$.

**Neighborhood size:** $|\mathcal{N}(s)| = \frac{n(n-1)}{2}$ for the strict version (all pairs), or up to $O(n^2)$ for extended variants.

**Origin:** 2-OPT is a classical heuristic from routing (TSP). In the FSP context, reversal of a sub-sequence is a structurally different operation from insertion — it **simultaneously repositions multiple jobs** while preserving their relative order within the reversed segment.

**Extended 2-OPT (used here):** Unlike the "simple" 2-OPT that only reverses adjacent pairs, the extended version considers **all segment lengths** from 2 up to $n$. This dramatically enlarges the neighborhood and enables the discovery of improvements that short-range reversals would miss.

The 2-OPT engine is used in two modes:
- **`ls_2opt_C` (Extended Best Improvement):** Explore all $O(n^2)$ reversals, apply the globally best.
- **`ls_2opt_D` (Extended Change + Correction):** Apply the best full reversal **or** a partial re-reversal of the interior half — a hybrid move that goes beyond the standard 2-OPT neighborhood.

---

## 5. Exploration Strategies — Variant C and Variant D

The exploration strategy determines **how the neighborhood is scanned** and **which neighbor is selected** at each iteration. Both strategies share the same move engine (insertion or 2-OPT) but differ fundamentally in their speed/quality trade-off.

---

### 5.1 Variant C — Extended Best Improvement

**Strategy:** At each iteration, **evaluate the entire neighborhood** $\mathcal{N}(s)$ exhaustively and apply only the **globally best improving move**.

**Behavior:**
- One iteration = one full scan of all neighbors + one move (the best one found).
- The algorithm converges to a **local optimum** — a solution where no single move of the defined type can improve $C_{\max}$.
- Convergence is slower per iteration count but each step is guaranteed to be the maximally beneficial move available.

**Complexity per iteration:** $O(n^2 \times m)$ for insertion; $O(n^2 \times m)$ for 2-OPT.

**When it excels:** When the time budget is unconstrained (Part A of the benchmark). By always taking the steepest descent, Variant C finds deeper local optima and produces better GAP scores when allowed to run to convergence.

**Limitation:** Each iteration is computationally expensive. Under a fixed time budget (Part B), fewer iterations are completed compared to Variant D.

---

### 5.2 Variant D — First Improvement / Change + Correction

**For Insertion:** Scans neighbor pairs in **random order** and accepts the **first move that improves** $C_{\max}$, then immediately restarts the scan. This is classical "first improvement" local search.

**For 2-OPT:** Combines a standard best-improvement scan with an additional **correction step** — if a full reversal of $[i..j]$ does not improve the solution, the algorithm attempts a **partial re-reversal** of the two interior halves $[i..\text{mid}]$ and $[\text{mid}+1..j]$ independently. This hybrid move explores solutions that lie **outside the strict 2-OPT neighborhood**, enabling escapes from local optima that standard 2-OPT cannot reach.

**Behavior:**
- Faster iteration cycles — on average, the first improving neighbor is found after scanning half the neighborhood.
- More restart cycles within the same time budget, enabling broader exploration.
- May converge to a less deep local optimum than Variant C, but explores more of the search space when time is limited.

**When it excels:** Under a fixed CPU budget (Part B). More iterations = more chances to escape local optima via the metaheuristic's escape mechanism (tabu list, temperature, perturbation, or neighborhood switching).

---

### Summary: The 4 Move Engine × Strategy Combinations

| Label | Engine | Strategy | Neighborhood size | Per-iteration cost |
|-------|--------|----------|------------------|--------------------|
| **insert-C** | Insertion | Best Improvement | $n(n-1)$ | High — full scan always |
| **insert-D** | Insertion | First Improvement | $n(n-1)$ (avg $n(n-1)/2$) | Low — early exit |
| **2opt-C** | 2-OPT (extended) | Best Improvement | $n(n-1)/2$ | High — full scan always |
| **2opt-D** | 2-OPT (extended) | Change + Correction | $n(n-1)/2 + n(n-1)/4$ | Medium — full scan + correction |

---

## 6. Metaheuristics Implementation

All four algorithms share the same interface:

```python
algo(pt, s0, move='insert', strategy='C', ...) -> (best_sequence, best_cmax, elapsed_s)
```

They differ in **how they escape local optima** — the fundamental challenge of combinatorial optimization.

---

### 6.1 Tabu Search (TS)

**Escape mechanism:** Short-term memory that **forbids revisiting recently explored solutions**.

**Core idea:** At each iteration, TS evaluates all neighbors and selects the best one — even if it worsens the current solution. To prevent cycling back to recently visited solutions, applied moves are placed on a **tabu list** and forbidden for a fixed number of iterations (the **tenure**).

**Key components:**

| Component | Description |
|-----------|-------------|
| **Tabu list** | A dictionary mapping each applied move to the iteration until which it is forbidden |
| **Tenure** | How long a move stays tabu. Set adaptively: $\tau = \max(7,\ \lfloor n/4 \rfloor)$ |
| **Aspiration criterion** | A tabu move is allowed if it produces a solution **strictly better than the global best** — overriding the tabu status |
| **Strategy C** | All non-tabu neighbors are evaluated; the best is selected |
| **Strategy D** | Neighbors are scanned in random order; the first non-tabu improving neighbor is selected |

**Algorithm outline:**
```
Initialize: s = s0, best = s0
For iter = 1 to max_iter:
    Generate all neighbors of s
    Select best neighbor s' that is not tabu (or satisfies aspiration)
    Apply move; add move to tabu list with expiry = iter + tenure
    If s' is better than best: update best
Return best
```

**Strengths:** Systematic exploration, avoids cycling, effective on structured combinatorial problems. Does not require parameter tuning beyond tenure.

**Parameters:** `max_iter=300`, tenure auto-calibrated to instance size.

---

### 6.2 Simulated Annealing (SA)

**Escape mechanism:** **Probabilistic acceptance** of worsening moves, controlled by a decreasing "temperature".

**Core idea:** Inspired by the metallurgical annealing process, SA occasionally accepts moves that increase $C_{\max}$ — with a probability that decreases over time. Early in the search (high temperature), almost any move is accepted, enabling broad exploration. As temperature decreases, only improving moves are accepted, focusing the search.

**Metropolis acceptance criterion:**

$$P(\text{accept worsening move}) = \exp\!\left(\frac{-\Delta C}{T}\right)$$

where $\Delta C = C_{\text{new}} - C_{\text{current}} > 0$ and $T$ is the current temperature.

**Key components:**

| Component | Description |
|-----------|-------------|
| **Initial temperature $T_0$** | Auto-calibrated: $T_0 = C_{\max}(S_0) \times 0.02 / \ln 2$ so that ~50% of +2% worsening moves are accepted initially |
| **Cooling schedule** | Geometric: $T \leftarrow \alpha \times T$ with $\alpha = 0.97$ |
| **Inner loops** | Strategy C: $n$ random moves per temperature step; Strategy D: 1 move per step |
| **Stopping** | When $T < 0.1$ or iteration limit reached |

**Algorithm outline:**
```
Initialize: T = T0, s = s0, best = s0
While T > 0.1:
    For inner_loops iterations:
        Generate random neighbor s'
        ΔC = C(s') - C(s)
        If ΔC < 0: accept s'
        Else: accept s' with probability exp(-ΔC / T)
        Update best if improved
    T = α × T
Return best
```

**Strengths:** Simple to implement, good at escaping deep local optima early in the search, theoretically converges to the global optimum (with logarithmic cooling). Strategy D (1 inner loop per temperature) produces faster cooling and more temperature steps within a fixed budget.

**Parameters:** `alpha=0.97`, $T_0$ auto-calibrated.

---

### 6.3 Iterated Local Search (ILS)

**Escape mechanism:** **Perturbation (shaking)** followed by a restart of the local search from a modified solution.

**Core idea:** ILS addresses the limitation that local search always gets stuck at local optima. Rather than abandoning the good solution found, ILS **perturbs it** (applying a sequence of random moves to "kick" it away), then re-applies the local search from the perturbed starting point. If the new local optimum is better, it replaces the current best.

**Perturbation operator:** Applies `strength` random insertion moves to the current solution, where `strength = max(2, n // 5)`. This is strong enough to escape the current attraction basin but preserves some structure of the good solution found.

**Key components:**

| Component | Description |
|-----------|-------------|
| **Local search** | Full local search using the selected move engine (insert-C/D or 2opt-C/D) |
| **Perturbation** | `strength` random insertions applied to the current solution |
| **Acceptance** | Greedy: only accept the new solution if it improves $C_{\max}$ |
| **Iterations** | `max_iter=60` (or time-limited in Part B) |

**Algorithm outline:**
```
Initialize: s* = LocalSearch(s0)
For iter = 1 to max_iter:
    s' = Perturb(s*, strength)           # shaking
    s'' = LocalSearch(s')                 # re-optimization
    If C(s'') < C(s*): s* = s''           # greedy acceptance
Return s*
```

**Strengths:** Leverages the power of the local search engine while escaping local optima through structured perturbation. Simple, effective, and the perturbation strength can be tuned to control the exploration radius.

**Parameters:** `max_iter=60`, `perturb_strength = max(2, n // 5)`.

---

### 6.4 Variable Neighborhood Search (VNS)

**Escape mechanism:** **Dynamic switching between multiple neighborhood structures** to systematically explore different regions of the search space.

**Core idea:** VNS is based on the observation that a local optimum in one neighborhood is not necessarily a local optimum in a different neighborhood. By switching between neighborhoods when stuck, VNS can escape local optima that a single-neighborhood search cannot avoid.

**Three neighborhood structures used:**

| Structure | Operation | Purpose |
|-----------|-----------|---------|
| **N1** | Primary engine (selected move + strategy) | Fine-grained improvement |
| **N2** | Alternative engine (insert ↔ 2opt, same strategy) | Cross-neighborhood exploration |
| **N3** | Heavy shaking (`strength = max(4, n // 3)`) + primary engine | Long-range escape from deep local optima |

**Algorithm outline:**
```
Initialize: s* = LocalSearch(s0), k = 1
For iter = 1 to max_iter:
    While k ≤ 3:
        If k = 1: x = Perturb(s*, small); x' = LocalSearch_N1(x)
        If k = 2: x = Perturb(s*, small); x' = LocalSearch_N2(x)
        If k = 3: x = Perturb(s*, large); x' = LocalSearch_N1(x)
        If C(x') < C(s*):
            s* = x'; k = 1          # improvement found: restart from N1
        Else:
            k = k + 1               # no improvement: try next neighborhood
Return s*
```

**Key principle — neighborhood ordering:** VNS always restarts from $k=1$ (the primary neighborhood) whenever an improvement is found. This exploits the assumption that N1 is the most efficient neighborhood. It only switches to larger/alternative neighborhoods when the current neighborhood is exhausted.

**Strengths:** Systematic, deterministic in structure (unlike SA's probabilistic acceptance), highly effective when neighborhoods are complementary. VNS benefits the most from combining insertion and 2-OPT, since they explore fundamentally different types of structural changes.

**Parameters:** `max_iter=60`, shaking strengths `n//6` (N1/N2) and `n//3` (N3).

---

### Comparison Summary

| Algorithm | Escape mechanism | Memory | Randomness | Key parameter |
|-----------|-----------------|--------|------------|---------------|
| **TS** | Tabu list (forbid recent moves) | Short-term | Deterministic | Tenure $\tau$ |
| **SA** | Temperature (probabilistic acceptance) | None | High | Cooling rate $\alpha$ |
| **ILS** | Perturbation + local search restart | Incumbent solution | Moderate | Perturbation strength |
| **VNS** | Neighborhood switching | Incumbent solution | Low | Number of structures $k_{\max}$ |

---

## 7. Experimental Protocol

### The 32-Configuration Factorial Design

$$2\ (S_0) \times 2\ (\text{Engine}) \times 2\ (\text{Strategy}) \times 4\ (\text{Algorithms}) = 32\ \text{configurations}$$

| Factor | Options |
|--------|---------|
| Initial solution $S_0$ | NEH (high quality) · CDS (medium quality) |
| Move engine | Insertion · 2-OPT |
| Strategy | C — Best Improvement · D — First/Change+Correction |
| Algorithm | Tabu Search · Simulated Annealing · ILS · VNS |

**Per configuration:** Each combination is run over **3 random seeds** and results are averaged to reduce stochastic variance. Reported metrics are `Cmax_avg`, `Cmax_best`, `GAP_avg`, `GAP_best`, and `Time_s`.

### Benchmark Instances

| Benchmark | Format | Size | Reference |
|-----------|--------|------|-----------|
| **Taillard** | `.fsp` | 20 jobs × 5 machines | Taillard (1993) — known lower bounds |
| **VRF** | `.txt` | 10 jobs × 5 machines | Vallada, Ruiz & Framinan (2015) |

---

## 8. Benchmark Methodology

### Part A — Taillard Benchmark: Absolute Quality (Free Convergence)

**Objective:** Measure the **absolute solution quality** of each configuration without time pressure.

**Protocol:**
- Each algorithm runs until **convergence** — no CPU time cap.
- Default iteration limits: TS=300, SA=geometric cooling, ILS=60, VNS=60.

**Metric:** GAP (%) vs. the Taillard lower bound.

**Key question:** *"Do our metaheuristics approach the theoretical lower bound?"*

**Analysis structure (one cell per algorithm):**
- Cell 1: Tabu Search — 8 combinations
- Cell 2: Simulated Annealing — 8 combinations
- Cell 3: ILS — 8 combinations
- Cell 4: VNS — 8 combinations
- Cell 5: Aggregate results — heatmap, top-10 ranking, factor analysis, GAP boxplots

---

### Part B — VRF Benchmark: Time-Constrained Performance

**Objective:** Measure **efficiency under a fixed CPU budget** — simulating real operational conditions.

**Protocol:**
- Each algorithm is stopped after `TIME_LIMIT = 10` seconds regardless of convergence.
- All algorithms use `max_iter=99999` (effectively unlimited), relying solely on the time limit.

**Metric:** GAP (%) vs. machine-load lower bound.

**Key question:** *"Does Variant D (fast, more restarts) outperform Variant C (thorough, fewer restarts) under time pressure?"*

**Analysis structure (one cell per algorithm):**
- Cell 1: Tabu Search — 8 combinations
- Cell 2: Simulated Annealing — 8 combinations
- Cell 3: ILS — 8 combinations
- Cell 4: VNS — 8 combinations
- Cell 5: Aggregate results — Strategy C vs D comparison, Quality vs Time scatter

---

## 9. Results Analysis & Synthesis

### Robustness Analysis ($S_0$ Quality)

**Question:** Does a poor initial solution (CDS) prevent reaching a good final solution?

- **Small NEH–CDS gap** (<1% in final GAP): The metaheuristic successfully compensates for a weak start — it is **robust to initialization**.
- **Large NEH–CDS gap**: The initial solution quality directly influences the final result — initialization **matters** for this algorithm.

### Move Engine Analysis

**Question:** Which engine (Insertion or 2-OPT) is better suited to the FSP structure?

Insertion typically outperforms 2-OPT on the FSP because:
1. It explores a larger neighborhood ($n(n-1)$ vs $n(n-1)/2$ moves).
2. Reinsertion moves mirror the natural structure of scheduling decisions.
3. Extended 2-OPT's reversals can disrupt globally good partial orderings.

However, 2-OPT-D's correction step may compensate on certain instance types.

### Exploration Strategy Analysis

**Question:** Is the extra computational cost of Variant C justified?

| Scenario | Expected winner | Reason |
|----------|----------------|--------|
| **Part A** (free convergence) | **Variant C** | Steepest descent finds deeper local optima |
| **Part B** (time-constrained) | **Variant D** | More restart cycles within budget |

### Champion Selection

The best-performing configuration (lowest average GAP across all instances) is designated the **champion** and serves as the baseline configuration for **Phase 2 — Population-Based Metaheuristics** (genetic algorithms, GRASP, memetic algorithms).

---

## 10. Notebook Structure

| Section | Content | Cells |
|---------|---------|-------|
| **0** | Imports & instance loading (Taillard + VRF parsers) | 2–5 |
| **1** | Core helpers: `compute_cmax`, `compute_gap` | 6–7 |
| **2** | Construction heuristics: NEH & CDS | 8–9 |
| **3** | Move engines: `ls_insert_C/D`, `ls_2opt_C/D`, MOTORS registry | 10–13 |
| **4** | Metaheuristics: TS, SA, ILS, VNS + smoke test | 14–19 |
| **5** | Benchmark engine: `run_benchmark_single_algo` | 20–21 |
| **6** | **Part A** — Taillard benchmark (4 algo cells + 4 viz cells) | 22–35 |
| **7** | **Part B** — VRF benchmark (4 algo cells + 2 viz cells) | 36–48 |
| **8** | Synthesis: radar chart, 2×2 summary grid, textual report | 49–53 |

### Key Functions

```
compute_cmax(sequence, pt)          → C_max value
compute_gap(cmax, reference)        → GAP (%)

neh_heuristic(pt)                   → (sequence, cmax)
cds_heuristic(pt)                   → (sequence, cmax)

ls_insert_C(seq, pt)                → (sequence, cmax)
ls_insert_D(seq, pt)                → (sequence, cmax)
ls_2opt_C(seq, pt)                  → (sequence, cmax)
ls_2opt_D(seq, pt)                  → (sequence, cmax)

tabu_search(pt, s0, move, strategy, ...)        → (seq, cmax, time)
simulated_annealing(pt, s0, move, strategy, ...) → (seq, cmax, time)
ils(pt, s0, move, strategy, ...)                → (seq, cmax, time)
vns(pt, s0, move, strategy, ...)                → (seq, cmax, time)

run_benchmark_single_algo(inst, algo_name, ...)  → pd.DataFrame (8 rows)
```

---

*Phase 1 complete — champion configuration carries forward to Phase 2: Population-Based Metaheuristics.*
