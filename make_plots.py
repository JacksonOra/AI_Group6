"""
make_plots.py - makes the charts for slides 9-11 from results/run_*.csv

Run it from the AI_Group6 folder AFTER run_many.py has finished:
    python make_plots.py
Charts are saved in the plots/ folder.
"""
import glob, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---- settings you can change -------------------------------------------
INSTANCES = ["comp01", "comp11", "comp05", "comp02"]   # order on the charts
TIME_LIMIT = 60
BREAKDOWN_INSTANCES = ["comp01", "comp11"]             # instances for the cost-breakdown chart
# -------------------------------------------------------------------------

files = sorted(glob.glob("results/run_*.csv"))
if not files:
    raise SystemExit("No results/run_*.csv files found. Run run_many.py first.")
print("Using:", files)
df = pd.concat([pd.read_csv(f).assign(run=i + 1) for i, f in enumerate(files)], ignore_index=True)

for c in ["runtime_sec", "cost", "RoomCapacity", "MinWorkingDays", "CurriculumCompactness", "RoomStability"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df["invalid"] = df["valid"].astype(str) == "False"
insts = [i for i in INSTANCES if i in set(df.instance)]

# ---- summary table (also saved as CSV) ---------------------------------
rows = []
for (inst, solver), g in df.groupby(["instance", "solver"]):
    ok = g[g.cost.notna()]
    rows.append(dict(instance=inst, solver=solver, runs=len(g), timetables_found=len(ok),
                     mean_cost=ok.cost.mean(), min_cost=ok.cost.min(), max_cost=ok.cost.max(),
                     mean_runtime_s=round(g.runtime_sec.mean(), 2), max_runtime_s=g.runtime_sec.max(),
                     any_invalid=bool(g.invalid.any())))
S = pd.DataFrame(rows)
os.makedirs("plots", exist_ok=True)
S.to_csv("plots/summary.csv", index=False)
print(S.to_string(index=False))

# ---- look ---------------------------------------------------------------
INK, SUB, GRID = "#191919", "#666666", "#e6e6e6"
COL = {"csp": "#257de0", "sat": "#f47230", "mip": "#00b894", "greedy": "#b0b0b0"}
NAME = {"csp": "CSP", "sat": "SAT", "mip": "MIP", "greedy": "Greedy"}
SOLV = ["csp", "sat", "mip", "greedy"]
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": SUB,
                     "xtick.color": SUB, "ytick.color": SUB, "axes.edgecolor": GRID})
def clean(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
def row(i, s):
    r = S[(S.instance == i) & (S.solver == s)]
    return r.iloc[0] if len(r) else None
nruns = df.run.nunique()

# ---- Chart 1: average cost (slide 9) -----------------------------------
fig, axs = plt.subplots(1, len(insts), figsize=(13.33, 5.2), squeeze=False)
for ax, i in zip(axs[0], insts):
    for k, s in enumerate(SOLV):
        r = row(i, s)
        if r is None: continue
        if r.timetables_found == 0:
            ax.text(k, 0, f"no timetable\nfound ({r.runs}/{r.runs})", ha="center", va="bottom", fontsize=8.5, color=SUB)
            continue
        ax.bar(k, r.mean_cost, color=COL[s], width=.72)
        lab = f"{r.mean_cost:,.0f}" if (r.mean_cost >= 10 or r.mean_cost == 0) else f"{r.mean_cost:.1f}"
        if r.any_invalid: lab += "*"
        ax.text(k, r.mean_cost, lab, ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_xticks(range(4)); ax.set_xticklabels([NAME[s] for s in SOLV], fontsize=9)
    ax.set_title(i, fontsize=12, loc="left"); ax.margins(y=.14); ax.set_xlim(-.8, 3.5); clean(ax)
fig.suptitle("Average timetable cost by solver (lower is better)", x=.01, ha="left", fontsize=15, fontweight="bold")
fig.text(.01, .01, f"Mean of {nruns} runs, {TIME_LIMIT} s limit. * a run broke a hard constraint (invalid timetable).", fontsize=9, color=SUB)
fig.tight_layout(rect=(0, .04, 1, .94)); fig.savefig("plots/slide9_cost.png", dpi=200); plt.close()

# ---- Chart 2: average runtime (slide 10) -------------------------------
fig, ax = plt.subplots(figsize=(13.33, 5.2)); w = .2
ymax = max(S.max_runtime_s.max(), TIME_LIMIT) * 1.2
for k, s in enumerate(SOLV[:3]):
    for j, i in enumerate(insts):
        r = row(i, s)
        if r is None: continue
        x = j + (k - 1) * w * 1.1; v = r.mean_runtime_s
        ax.bar(x, v, width=w, color=COL[s], label=NAME[s] if j == 0 else None)
        lab = f"{v:.1f}s" if v >= 1 else f"{v:.2f}s"
        if TIME_LIMIT * .93 <= v <= TIME_LIMIT: ax.text(x, v - 1.5, lab, ha="center", va="top", fontsize=9)
        else: ax.text(x, v + 1.3, lab, ha="center", va="bottom", fontsize=9)
ax.axhline(TIME_LIMIT, color=INK, lw=1.2, ls="--"); ax.text(-.48, TIME_LIMIT + 1.3, f"{TIME_LIMIT} s time limit", ha="left", fontsize=10)
ax.set_xticks(range(len(insts))); ax.set_xticklabels(insts, fontsize=11); ax.set_ylabel("Mean runtime (seconds)")
ax.set_ylim(0, ymax); clean(ax); ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=11)
ax.set_title("Average runtime by solver", loc="left", fontsize=15, fontweight="bold", pad=14)
ax.text(0, -.12, f"Mean of {nruns} runs. A solver can run slightly past the limit.", transform=ax.transAxes, fontsize=9, color=SUB)
fig.tight_layout(); fig.savefig("plots/slide10_runtime.png", dpi=200); plt.close()

# ---- Chart 3: where the cost comes from --------------------------------
parts = ["RoomCapacity", "MinWorkingDays", "CurriculumCompactness", "RoomStability"]
PC = ["#257de0", "#f47230", "#00b894", "#f2a600"]
bi = [i for i in BREAKDOWN_INSTANCES if i in insts]
fig, axs = plt.subplots(1, len(bi), figsize=(13.33, 5.2), squeeze=False)
for ax, i in zip(axs[0], bi):
    sub = [s for s in ["csp", "sat", "mip"] if row(i, s) is not None and row(i, s).timetables_found > 0]
    bottoms = np.zeros(len(sub))
    for p, c in zip(parts, PC):
        vals = np.array([df[(df.instance == i) & (df.solver == s)][p].mean() for s in sub], dtype=float)
        vals = np.nan_to_num(vals)
        ax.bar(range(len(sub)), vals, bottom=bottoms, color=c, width=.62, edgecolor="white", linewidth=1.5,
               label=p if i == bi[0] else None)
        bottoms += vals
    for k, t in enumerate(bottoms): ax.text(k, t, f"{t:,.0f}", ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(sub))); ax.set_xticklabels([NAME[s] for s in sub], fontsize=11)
    ax.set_title(i, loc="left", fontsize=12); ax.margins(y=.12); clean(ax)
fig.legend(*axs[0][0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=10, bbox_to_anchor=(.5, 0))
fig.suptitle("Where the cost comes from (soft-constraint penalties)", x=.01, ha="left", fontsize=15, fontweight="bold")
fig.tight_layout(rect=(0, .07, 1, .93)); fig.savefig("plots/slide10_cost_breakdown.png", dpi=200); plt.close()
print("\nDone. Charts are in the plots/ folder.")
