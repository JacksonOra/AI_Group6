"""
run_experiments.py - run every solver on every instance, check each result,
and save everything to results/results.csv (open it in Excel or pandas).

Press F5. Edit only the three settings blocks below.
"""

import csv
import os
import sys
import time
from scheduler_tools import load_instance, evaluate, save_solution, outcome

# ---- SETTINGS 1: which instances ---------------------------------------
INSTANCES = [
    "test_instances/tiny.ctt",
    "test_instances/tiny_impossible.ctt",
    "datasets/comp01.ctt",
    # "datasets/comp05.ctt",
    # "datasets/comp11.ctt",
]

# ---- SETTINGS 2: time limit per solver per instance (seconds) ----------
TIME_LIMIT = 60

# ---- SETTINGS 3: which solvers -----------------------------------------
# Each solver lives in its own folder under solvers/. Uncomment its three lines
# once it has a solve(instance, time_limit) function returning make_solution(...).
SOLVERS = []

# sys.path.insert(0, "solvers/csp")
# from csp_solver import solve as csp_solve
# SOLVERS.append(("csp", csp_solve))

# sys.path.insert(0, "solvers/sat")
# from sat_solver import solve as sat_solve
# SOLVERS.append(("sat", sat_solve))

# sys.path.insert(0, "solvers/mip")
# from mip_solver import solve as mip_solve
# SOLVERS.append(("mip", mip_solve))

from greedy_baseline import solve as greedy_solve           # simple reference solver
SOLVERS.append(("greedy", greedy_solve))
# -------------------------------------------------------------------------


def run_one(name, solve, instance):
    """Run one solver safely: time it, and turn a crash into a 'error' row instead of stopping everything."""
    start = time.time()
    try:
        solution = solve(instance, TIME_LIMIT)
        error = ""
    except Exception as e:                      # a crashing solver shouldn't stop the other runs
        solution = {"solver": name, "timed_out": False, "assignments": []}
        error = f"{type(e).__name__}: {e}"
    solution["runtime_sec"] = round(time.time() - start, 3)
    return solution, error


if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    rows = []
    for path in INSTANCES:
        instance = load_instance(path)
        short = os.path.splitext(os.path.basename(path))[0]
        for name, solve in SOLVERS:
            print(f"Running {name} on {short} ...", flush=True)
            solution, error = run_one(name, solve, instance)
            result = evaluate(instance, solution)
            has_timetable = len(solution["assignments"]) > 0
            if has_timetable:
                save_solution(solution, f"results/{short}_{name}.sol")
            rows.append({
                "instance": short,
                "solver": name,
                "outcome": "crashed" if error else outcome(solution),
                "timed_out": solution["timed_out"],
                "runtime_sec": solution["runtime_sec"],
                "over_time_limit": solution["runtime_sec"] > TIME_LIMIT,
                "valid": result["valid"] if has_timetable else "",
                "hard_violations": sum(result["hard"].values()) if has_timetable else "",
                **({k: v for k, v in result["soft"].items()} if has_timetable else {k: "" for k in result["soft"]}),
                "cost": result["cost"] if has_timetable else "",
                "error": error,
            })

    with open("results/results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n{'instance':<18}{'solver':<12}{'outcome':<24}{'time (s)':>9}{'valid':>7}{'hard':>6}{'cost':>7}")
    for r in rows:
        print(f"{r['instance']:<18}{r['solver']:<12}{r['outcome']:<24}{r['runtime_sec']:>9}"
              f"{str(r['valid']):>7}{str(r['hard_violations']):>6}{str(r['cost']):>7}"
              + (f"   {r['error']}" if r["error"] else ""))
    print("\nSaved results/results.csv and one .sol file per timetable in results/")