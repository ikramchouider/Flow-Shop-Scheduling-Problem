# 🧬 Genetic Algorithm for the Flow Shop Scheduling Problem

A complete, research-grade Python implementation of a Genetic Algorithm (GA) applied to the **Flow Shop Scheduling Problem (FSP)**, covering all standard GA operators, multiple variants, parameter sensitivity analysis, and benchmarking against Taillard instances.

---

## Table of Contents

1. [Problem Overview](#1-problem-overview)
2. [Project Structure](#2-project-structure)
3. [Dependencies](#3-dependencies)
4. [How to Run](#4-how-to-run)
5. [Notebook Walkthrough](#5-notebook-walkthrough)
   - [Section 1 — Problem Definition](#section-1--problem-definition)
   - [Section 2 — Data & Utilities](#section-2--data--utilities)
   - [Section 3 — GA Building Blocks](#section-3--ga-building-blocks)
   - [Section 4 — Main GA Loop](#section-4--main-ga-loop)
   - [Section 5 — Convergence Visualisation](#section-5--convergence-visualisation)
   - [Section 6 — Gantt Chart Generator](#section-6--gantt-chart-generator)
   - [Section 7 — Taillard Benchmark Experiments](#section-7--taillard-benchmark-experiments)
   - [Section 8 — Operator Comparison Grid](#section-8--operator-comparison-grid)
   - [Section 9 — Parameter Sensitivity Analysis](#section-9--parameter-sensitivity-analysis)
   - [Section 10 — Initialization Strategy Comparison](#section-10--initialization-strategy-comparison)
   - [Section 11 — Summary & Results Table](#section-11--summary--results-table)
6. [GA Parameters Reference](#6-ga-parameters-reference)
7. [Operator Reference](#7-operator-reference)
8. [Key Findings](#8-key-findings)

---

## 1. Problem Overview

The **Flow Shop Scheduling Problem (FSP)** is a classical combinatorial optimization problem in operations research and computer science.

### Setup

Given:
- **n jobs** `{J₁, J₂, ..., Jₙ}` that each need to be processed
- **m machines** `{M₁, M₂, ..., Mₘ}` arranged in sequence
- A **processing time matrix** `p[i][j]` — the time it takes to process job `j` on machine `i`

### Constraints

- Every job must be processed on **every machine**, always in the same order `M₁ → M₂ → ... → Mₘ`
- Each machine can handle **at most one job at a time**
- Each job can be on **at most one machine at a time**

### Objective

Find a **permutation π of jobs** that minimizes the **makespan** — the total time until all jobs are fully completed:

```
C_max(π) = max_j C[m][π(j)]
```

Where `C[j][m]` is the completion time of the `j`-th scheduled job on machine `m`, computed by the recurrence:

```
C[j][m] = max(C[j][m-1], C[j-1][m]) + p[π(j)][m]
```

### Why it's hard

The FSP is **NP-hard for m ≥ 3 machines** (Johnson's theorem). The search space grows as `n!` — for just 20 jobs that's over 2.4 × 10¹⁸ possible orderings. This makes exact methods impractical for large instances, which is why metaheuristics like **Genetic Algorithms** are used.

### Why GA for FSP?

- GAs explore the permutation space **globally**, avoiding getting trapped in local optima
- **Crossover** naturally recombines good job orderings from two parent solutions
- **Mutation** introduces diversity and explores new regions of the search space
- GAs are easy to **hybridize** with constructive heuristics like NEH for faster convergence

---

## 2. Project Structure

```
.
├── GA_FSP_Complete.ipynb        # Main notebook (all code and experiments)
└── utils/
    └── benchmarks/
        ├── 20_5.txt             # Taillard instances: 20 jobs × 5 machines
        ├── 50_10.txt            # Taillard instances: 50 jobs × 10 machines
        └── 100_10.txt           # Taillard instances: 100 jobs × 10 machines
```

The benchmark files follow the standard **Taillard format**, which includes the number of jobs, machines, upper bound, and lower bound for each instance.

---

## 3. Dependencies

```
numpy
pandas
matplotlib
```

Install with:

```bash
pip install numpy pandas matplotlib
```

The notebook uses only the Python standard library beyond these three packages.

---

## 4. How to Run

```bash
jupyter notebook GA_FSP_Complete.ipynb
```

Run cells **top to bottom**. The benchmark files must be present at `./utils/benchmarks/` before the data-loading cells in Section 2 are executed. All subsequent sections depend on the data loaded there.

---

## 5. Notebook Walkthrough

### Section 1 — Problem Definition

Formally defines the FSP with mathematical notation, explains why it is NP-hard, and motivates the use of a Genetic Algorithm as the solving metaheuristic.

---

### Section 2 — Data & Utilities

**`read_flow_shop_data(file_path, machine_count, job_count)`**

Parses a Taillard benchmark file and returns a list of instance dictionaries, each containing:

| Key | Description |
|-----|-------------|
| `n_jobs` | Number of jobs |
| `n_machines` | Number of machines |
| `processing_times` | NumPy array of shape `(n_jobs, n_machines)` |
| `upper_bound` | Best known solution makespan |
| `lower_bound` | Theoretical lower bound on makespan |

Three benchmark sets are loaded:

| Variable | File | Instances |
|----------|------|-----------|
| `bench_20_5` | `20_5.txt` | 20 jobs × 5 machines |
| `bench_50_10` | `50_10.txt` | 50 jobs × 10 machines |
| `bench_100_10` | `100_10.txt` | 100 jobs × 10 machines |

---

### Section 3 — GA Building Blocks

All the fundamental components of the GA are implemented here as standalone, reusable functions.

#### 3.1 Fitness Function — `calculate_makespan`

Computes `C_max` for a given job sequence using the standard DP recurrence. This is the **objective function** — lower is better.

```python
calculate_makespan(processing_times, sequence)
# Returns: int — the makespan for the given job ordering
```

#### 3.2 Population Initialization

Two strategies are provided, both returning a list of `pop_size` permutations:

| Function | Strategy | When to use |
|----------|----------|-------------|
| `init_population_random` | All individuals are random permutations | Maximum initial diversity |
| `init_population_neh_seeded` | One NEH-constructed individual + rest random | Better initial quality, faster convergence |

**The NEH heuristic** (`neh_algorithm`) is a greedy constructive method:
1. Sort jobs by decreasing total processing time
2. Start with the two best jobs in their optimal order
3. Insert each remaining job at the position that minimizes the current makespan

NEH is not optimal but produces high-quality solutions quickly, making it an excellent seed for the GA population.

#### 3.3 Selection Operators

The `selection` function selects `n_selected` parent individuals from the population. Fitness is **inversely proportional to makespan** (smaller makespan = better).

| Strategy | How it works | Pressure | Notes |
|----------|-------------|----------|-------|
| `roulette` | Each individual's selection probability is proportional to `1/makespan` | Medium | Risk of dominance by very fit individuals |
| `rank` | Individuals are ranked; weights decrease linearly from best to worst | Medium-Low | Less sensitive to outliers than roulette |
| `tournament` | `k` random individuals compete; the one with the best fitness wins | Controllable via `k` | **Recommended** — best diversity/pressure balance |
| `elitism` | Always picks the top `n_selected` individuals | Very High | Risk of premature convergence |

#### 3.4 Crossover Operators

All crossover operators take two parent permutations and return two child permutations. A critical requirement for FSP is that children must be **valid permutations** (each job appears exactly once).

| Operator | Key | How it works | FSP Suitability |
|----------|-----|-------------|-----------------|
| One-Point | `ONE` | Copy prefix from P1, suffix from P2; repair duplicates | Simple; loses relative order |
| Two-Point | `TWO` | Copy a middle segment from P2, rest from P1; repair duplicates | Good default |
| Order Crossover | `OX` | Inherit a segment from P1, fill remaining slots in P2's relative order | ✅ FSP-native; preserves job order |
| Partially Mapped | `PMX` | Inherit a segment; resolve conflicts via position mapping | ✅ Best for permutations |
| Cycle Crossover | `CX` | Trace cycles between parents; no repair needed | Strong position preservation |

**Repair function** (`_repair_duplicates`): Used by ONE and TWO to fix the invalid permutations that na­ïve single/two-point crossover produces. It identifies duplicate values and replaces them with missing jobs in a single clean O(n) pass — no `while True` loops, no hang risk.

#### 3.5 Mutation Operators

Each operator is applied to a single individual with probability `mutation_rate`. They are ordered by how much they disrupt the current solution:

| Operator | What it does | Disruption level |
|----------|-------------|------------------|
| `swap` | Exchange two random jobs | Very Low |
| `shift` | Move one job one step left or right | Very Low |
| `insert` | Remove a job and reinsert it at a random position | Low–Medium |
| `inversion` | Reverse a random sub-sequence | Medium |
| `scramble` | Randomly shuffle a random sub-segment | High |

For FSP, **low-disruption mutations** (`insert`, `swap`) tend to work best because they make small, targeted improvements rather than large random jumps.

#### 3.6 Replacement Strategies

Determines how the new generation is formed from the old population and the newly generated children:

| Strategy | Behavior | Notes |
|----------|----------|-------|
| `generational` | Entire population replaced by children | Maximum exploration; risks quality regression |
| `elitist_gen` | Best `elite_k` individuals from old population survive; rest replaced by children | **Recommended** — prevents regression |
| `steady_state` | Children replace the worst individuals only if they improve on them | Slow but steady quality improvement |

#### 3.7 Local Search — Memetic GA

Two local search operators can be optionally applied to each child after mutation, turning the GA into a **Memetic GA**:

| Operator | What it does | Cost |
|----------|-------------|------|
| `local_search_2opt` | Tries all O(n²) pairwise swaps; keeps the best improvement | O(n² × makespan) per individual |
| `local_search_insert` | Tries reinserting each job at every other position; keeps the best | O(n² × makespan) per individual |

Applied with probability `ls_apply_prob` (default 10%) to avoid excessive runtime. Local search is implemented but **not used in the main benchmark experiments** — it is available as an extension.

---

### Section 4 — Main GA Loop

**`genetic_algorithm(...)`** — the complete GA with all components wired together.

The algorithm runs for up to `num_iterations` generations and stops early if no improvement is found for `stagnation_limit` consecutive generations.

**Each generation performs these 7 steps:**

```
1. Selection        — choose n_parents from current population
2. Crossover        — pair parents and produce children (with prob crossover_prob)
3. Mutation         — perturb each child (with prob mutation_prob)
4. Local Search     — optionally refine each child (with prob ls_apply_prob)
5. Replacement      — form the new population
6. Track best       — update best solution found so far
7. Stagnation check — stop if no improvement for stagnation_limit generations
```

**Returns:**
- `best_seq` — the best job permutation found (list of job indices)
- `best_cost` — its makespan (integer)
- `history` — list of `(generation, best_cost_so_far)` tuples for plotting convergence

---

### Section 5 — Convergence Visualisation

**`plot_convergence(history_dict, optimal, title)`**

Plots how the best makespan evolves over generations. Can overlay multiple runs/configurations for comparison. A horizontal dashed red line marks the known upper bound (best known solution).

---

### Section 6 — Gantt Chart Generator

**`generate_gantt_chart(processing_times, sequence, title)`**

Visualizes the final job schedule as a Gantt chart:
- **Y-axis**: machines M1 to Mm
- **X-axis**: time
- Each colored bar represents one job being processed on one machine
- Job IDs are labeled inside the bars
- The makespan is shown in the chart title

This makes it easy to visually inspect the resulting schedule for overlaps, idle time, and overall structure.

---

### Section 7 — Taillard Benchmark Experiments

Three experiments are run on progressively larger Taillard instances to evaluate the GA's performance.

#### Instance 1 — 20 jobs × 5 machines (Instance 0, UB = 1278)

```python
genetic_algorithm(pt,
    pop_size=40, selection_method='tournament', tournament_k=3,
    crossover_op='OX', mutation_op='insert', mutation_prob=0.05,
    replacement='elitist_gen', elite_k=2,
    num_iterations=300, stagnation_limit=50, init_method='neh_seeded', seed=0)
```

Reports: GA makespan, gap from upper bound (%), elapsed time, best sequence, convergence curve, and Gantt chart.

#### Instance 2 — 50 jobs × 10 machines (Instance 1, UB = 2892)

```python
genetic_algorithm(pt50,
    pop_size=50, crossover_op='PMX', mutation_op='insert',
    num_iterations=400, stagnation_limit=60, init_method='neh_seeded', seed=0)
```

#### Instance 3 — 100 jobs × 10 machines (Instance 4, UB = 5468)

```python
genetic_algorithm(pt100,
    pop_size=60, crossover_op='PMX', mutation_op='insert',
    num_iterations=500, stagnation_limit=80, init_method='neh_seeded', seed=0)
```

For each experiment, the **quality gap** from the upper bound is reported as:

```
Δ from UB (%) = (GA makespan - UB) / UB × 100
```

---

### Section 8 — Operator Comparison Grid

A **3 × 4 grid experiment** comparing all combinations of:
- **3 selection methods**: roulette, rank, tournament
- **4 crossover operators**: ONE, TWO, OX, PMX

Each combination is run **20 times** (different seeds) on the 20×5 instance with fixed settings (`pop_size=30`, `mutation_op='swap'`, `Pm=0.05`, `iterations=150`, `elite_k=1`).

Results are displayed as a **heatmap of mean makespan**, using a Red→Yellow→Green color scale where green = better. This makes it easy to spot which operator combinations consistently find good solutions.

---

### Section 9 — Parameter Sensitivity Analysis

Investigates the effect of two key hyperparameters on solution quality using **box plots** over 5 runs each.

**Population size** tested at: `[10, 20, 30, 50, 100]`

Examines the quality vs. computation time trade-off. Larger populations explore more of the search space per generation but take longer.

**Mutation probability** tested at: `[0.01, 0.05, 0.10, 0.20]`

Examines the exploration vs. exploitation trade-off. Too low = slow convergence; too high = random search.

Both experiments use the OX crossover, tournament selection, and elitist generational replacement on the 20×5 instance.

---

### Section 10 — Initialization Strategy Comparison

Compares **Random initialization** vs **NEH-seeded initialization** on the 50×10 instance (Instance 0), using identical parameters for both runs.

The convergence curves of both strategies are plotted together to show:
- **Speed of initial convergence** — NEH-seeded typically starts much closer to the optimum
- **Final solution quality** — whether the head start translates to better final results

---

### Section 11 — Summary & Results Table

Aggregates the key results from Sections 7 and 10 into a single Pandas DataFrame with columns:

| Column | Description |
|--------|-------------|
| `Instance` | Benchmark size and instance number |
| `Upper Bound` | Best known makespan from literature |
| `NEH Makespan` | Makespan achieved by the NEH heuristic alone |
| `GA Makespan` | Best makespan found by the GA |
| `GA Δ from UB (%)` | Percentage gap from the upper bound |

---

## 6. GA Parameters Reference

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `processing_times` | `np.ndarray` | — | Shape `(n_jobs, n_machines)` |
| `pop_size` | `int` | `30` | Number of individuals in the population |
| `select_fraction` | `float` | `0.5` | Fraction of population used as parents |
| `selection_method` | `str` | `'tournament'` | `'roulette'`, `'rank'`, `'tournament'`, `'elitism'` |
| `tournament_k` | `int` | `2` | Tournament size (only for `'tournament'`) |
| `crossover_op` | `str` | `'TWO'` | `'ONE'`, `'TWO'`, `'OX'`, `'PMX'`, `'CX'` |
| `crossover_prob` | `float` | `0.9` | Probability of crossover vs. direct copy |
| `mutation_op` | `str` | `'swap'` | `'swap'`, `'insert'`, `'inversion'`, `'scramble'`, `'shift'` |
| `mutation_prob` | `float` | `0.05` | Per-individual mutation probability |
| `replacement` | `str` | `'elitist_gen'` | `'generational'`, `'elitist_gen'`, `'steady_state'` |
| `elite_k` | `int` | `1` | Elites preserved per generation (for `'elitist_gen'`) |
| `local_search` | `str \| None` | `None` | `None`, `'2opt'`, `'insert'` |
| `ls_apply_prob` | `float` | `0.1` | Probability of applying local search to each child |
| `num_iterations` | `int` | `200` | Maximum number of generations |
| `stagnation_limit` | `int` | `30` | Stop early if no improvement for this many generations |
| `init_method` | `str` | `'random'` | `'random'` or `'neh_seeded'` |
| `seed` | `int \| None` | `None` | Random seed for reproducibility |

---

## 7. Operator Reference

### Crossover Operators

```python
CROSSOVER_OPERATORS = {
    'ONE': crossover_one_point,   # simple, fast
    'TWO': crossover_two_point,   # good general default
    'OX':  crossover_ox,          # FSP-native, preserves relative order
    'PMX': crossover_pmx,         # best for permutations, position-aware
    'CX':  crossover_cx,          # cycle-based, no repair needed
}
```

### Mutation Operators

```python
MUTATION_OPERATORS = ['swap', 'insert', 'inversion', 'scramble', 'shift']
```

---

## 8. Key Findings

Based on the experiments in the notebook:

| Topic | Recommendation |
|-------|---------------|
| **Crossover** | OX and PMX are the strongest choices for FSP; they preserve valid permutations and respect job ordering relationships |
| **Selection** | Tournament (k=2 or k=3) gives the best balance between diversity and selection pressure |
| **Replacement** | Elitist generational with `elite_k=1` or `elite_k=2` prevents solution quality regression between generations |
| **Mutation** | Low-disruption operators (`insert`, `swap`) work best; keep `mutation_prob ≤ 0.10` |
| **Initialization** | NEH-seeded initialization provides meaningfully faster convergence, especially on larger instances (50+ jobs) |
| **Stop criterion** | Combining a stagnation window with a maximum iteration count is the most robust stopping strategy |
| **Memetic GA** | The 2-opt and insert local search operators are implemented and available — expected to improve results further at the cost of additional computation time |

---

*Benchmark instances are from the [Taillard FSP benchmark library](http://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/ordonnancement.html).*
