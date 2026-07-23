"""
Computes Table 1 statistics (Avg. Nodes, Max Nodes, Avg. Time, Max Time)
from the full B&B results, filtering to the nine configured TAI instances only
(excluding the small 8x5 reference instance).
"""

import pandas as pd

# ── Full results pasted directly from the notebook output ─────────────────────
rows = [
    # Method        Search  Instance      InitUB  Cmax  Nodes    Time
    ("LB2",         "BFS",  "Instance 1", 1064,   797,  1045,    0.4290),
    ("LB2",         "DFS",  "Instance 1", 1064,   797,  13320,   4.3487),
    ("LB3",         "BFS",  "Instance 1", 1064,   797,  1045,    0.8673),
    ("LB3",         "DFS",  "Instance 1", 1064,   797,  13320,   11.2177),
    ("NEH+LB2",     "BFS",  "Instance 1", 822,    797,  547,     0.3144),
    ("NEH+LB2",     "DFS",  "Instance 1", 822,    797,  1987,    1.1071),

    ("LB2",         "BFS",  "Instance 2", 1101,   825,  3556,    1.2536),
    ("LB2",         "DFS",  "Instance 2", 1101,   825,  4367,    1.6155),
    ("LB3",         "BFS",  "Instance 2", 1101,   825,  3556,    3.1722),
    ("LB3",         "DFS",  "Instance 2", 1101,   825,  4367,    3.6173),
    ("NEH+LB2",     "BFS",  "Instance 2", 844,    825,  2127,    1.1812),
    ("NEH+LB2",     "DFS",  "Instance 2", 844,    825,  1643,    0.9647),

    ("LB2",         "BFS",  "Instance 3", 1047,   874,  535,     0.2631),
    ("LB2",         "DFS",  "Instance 3", 1047,   874,  75895,   36.3253),
    ("LB3",         "BFS",  "Instance 3", 1047,   874,  535,     0.6220),
    ("LB3",         "DFS",  "Instance 3", 1047,   874,  75895,   57.3569),
    ("NEH+LB2",     "BFS",  "Instance 3", 886,    874,  154,     0.0930),
    ("NEH+LB2",     "DFS",  "Instance 3", 886,    874,  81,      0.0659),

    ("LB2",         "BFS",  "Instance 4", 1109,   801,  4701,    3.7542),
    ("LB2",         "DFS",  "Instance 4", 1109,   801,  7018,    5.5220),
    ("LB3",         "BFS",  "Instance 4", 1109,   801,  4701,    5.3183),
    ("LB3",         "DFS",  "Instance 4", 1109,   801,  7018,    7.0371),
    ("NEH+LB2",     "BFS",  "Instance 4", 841,    801,  3237,    2.8257),
    ("NEH+LB2",     "DFS",  "Instance 4", 841,    801,  5531,    3.9479),

    ("LB2",         "BFS",  "Instance 5", 1178,   843,  545,     0.2603),
    ("LB2",         "DFS",  "Instance 5", 1178,   843,  785,     0.3791),
    ("LB3",         "BFS",  "Instance 5", 1178,   843,  545,     0.5273),
    ("LB3",         "DFS",  "Instance 5", 1178,   843,  785,     0.8901),
    ("NEH+LB2",     "BFS",  "Instance 5", 880,    843,  109,     0.0883),
    ("NEH+LB2",     "DFS",  "Instance 5", 880,    843,  148,     0.1149),

    ("LB2",         "BFS",  "Instance 6", 1054,   787,  26695,   15.0626),
    ("LB2",         "DFS",  "Instance 6", 1054,   787,  9472,    6.1402),
    ("LB3",         "BFS",  "Instance 6", 1054,   787,  26695,   20.1570),
    ("LB3",         "DFS",  "Instance 6", 1054,   787,  9472,    7.9014),
    ("NEH+LB2",     "BFS",  "Instance 6", 791,    787,  7355,    4.5462),
    ("NEH+LB2",     "DFS",  "Instance 6", 791,    787,  7264,    4.0201),

    ("LB2",         "BFS",  "Instance 7", 1213,   863,  6054,    5.9133),
    ("LB2",         "DFS",  "Instance 7", 1213,   863,  3246,    2.5022),
    ("LB3",         "BFS",  "Instance 7", 1213,   863,  6054,    6.9972),
    ("LB3",         "DFS",  "Instance 7", 1213,   863,  3246,    3.6165),
    ("NEH+LB2",     "BFS",  "Instance 7", 904,    863,  3522,    3.0765),
    ("NEH+LB2",     "DFS",  "Instance 7", 904,    863,  2542,    2.0287),

    ("LB2",         "BFS",  "Instance 8", 1078,   866,  870,     0.6240),
    ("LB2",         "DFS",  "Instance 8", 1078,   866,  2756,    1.9180),
    ("LB3",         "BFS",  "Instance 8", 1078,   866,  870,     0.9291),
    ("LB3",         "DFS",  "Instance 8", 1078,   866,  2756,    2.2626),
    ("NEH+LB2",     "BFS",  "Instance 8", 893,    866,  639,     0.5454),
    ("NEH+LB2",     "DFS",  "Instance 8", 893,    866,  1110,    0.7000),

    ("LB2",         "BFS",  "Instance 9", 1003,   807,  586,     0.5992),
    ("LB2",         "DFS",  "Instance 9", 1003,   807,  288,     0.2432),
    ("LB3",         "BFS",  "Instance 9", 1003,   807,  586,     0.8742),
    ("LB3",         "DFS",  "Instance 9", 1003,   807,  288,     0.3378),
    ("NEH+LB2",     "BFS",  "Instance 9", 822,    807,  290,     0.2190),
    ("NEH+LB2",     "DFS",  "Instance 9", 822,    807,  158,     0.1384),
]

df = pd.DataFrame(rows, columns=["Bound", "Strategy", "Instance",
                                  "Init_UB", "Cmax", "Nodes", "Time"])

# ── Compute Table 1 ───────────────────────────────────────────────────────────
table = (
    df.groupby(["Bound", "Strategy"], sort=False)
    .agg(
        Avg_Nodes=("Nodes", "mean"),
        Max_Nodes=("Nodes", "max"),
        Avg_Time =("Time",  "mean"),
        Max_Time =("Time",  "max"),
    )
    .reset_index()
)

table["Avg_Nodes"] = table["Avg_Nodes"].round(0).astype(int)
table["Avg_Time"]  = table["Avg_Time"].round(2)
table["Max_Time"]  = table["Max_Time"].round(2)

# ── Display ───────────────────────────────────────────────────────────────────
order = [
    ("LB2",     "BFS"), ("LB2",     "DFS"),
    ("LB3",     "BFS"), ("LB3",     "DFS"),
    ("NEH+LB2", "BFS"), ("NEH+LB2", "DFS"),
]
table = table.set_index(["Bound", "Strategy"]).loc[order].reset_index()

print("\nTable 1 — B&B results on 9 instances (n=12, m=5)\n")
print(f"{'Bound':<10} {'Strategy':<10} {'Avg Nodes':>10} {'Max Nodes':>10} "
      f"{'Avg Time(s)':>12} {'Max Time(s)':>12}")
print("─" * 60)
for _, r in table.iterrows():
    print(f"{r['Bound']:<10} {r['Strategy']:<10} {r['Avg_Nodes']:>10,} "
          f"{r['Max_Nodes']:>10,} {r['Avg_Time']:>12.2f} {r['Max_Time']:>12.2f}")

print()

# ── Also print the LaTeX table rows for copy-paste ────────────────────────────
print("LaTeX rows (copy into tabular):\n")
for _, r in table.iterrows():
    print(f"{r['Bound']:<10} & {r['Strategy']} & "
          f"{r['Avg_Nodes']:,} & {r['Max_Nodes']:,} & "
          f"{r['Avg_Time']:.2f} & {r['Max_Time']:.2f} \\\\")