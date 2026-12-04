# AI Group 6: ITC 2007 Course Timetabling

We solve the ITC 2007 curriculum-based course timetabling problem three ways (CSP, SAT, MIP) and compare them on the official competition instances.

## Where things go

```
AI_Group6/
├── scheduler_tools.py      shared code: loads instances, scores solutions like the official validator
├── run_experiments.py      runs every solver on every instance -> results/results.csv
├── greedy_baseline.py      simple reference solver to compare against
├── make_demo.py            draws the saved timetables as a web page, for demos
├── solvers/
│   ├── csp/                Mason's CSP solver (CSP_solver.py)
│   ├── sat/                Yash's SAT solver (sat_solver.py)
│   └── mip/                Donavin's MIP solver (MIP_Scheduler.py)
├── datasets/               the 21 competition instances, comp01.ctt to comp21.ctt
├── test_instances/         two tiny instances with known answers, for debugging
└── results/                run output (ignored by git, so it stays empty in the repo)
```

**Solver owners:** put all of your code in your own folder under `solvers/`, as many files as you need. Only change files in your own folder; Jackson connects each solver to `run_experiments.py`.

## Setup (once)

Install the two packages the solvers need:

```
pip install "pulp<4" python-sat
```

PuLP runs the MIP (version 4 removed a function it uses). python-sat runs the SAT solver.

## How a solver plugs in

`run_experiments.py` calls one function per solver:

```python
solve(instance, time_limit)  ->  make_solution(assignments, name, timed_out)
```

- `instance` is the dict from `load_instance("datasets/comp01.ctt")` (format at the top of `scheduler_tools.py`).
- `assignments` has one `(course, room, day, period)` per lecture, e.g. `[("c0001", "B", 0, 3), ...]`.
- `timed_out` is `True` if the solver stopped because it ran out of time (it can still return its best timetable so far). It defaults to `False`.
- No timetable? Return `assignments = []`. With `timed_out=False`, that means "no valid timetable exists."
- The solver should stop by `time_limit` seconds. Every solver gets the same limit.

## Running things

```
python run_experiments.py                                   # all solvers x instances -> results/
python scheduler_tools.py datasets/comp01.ctt               # instance summary
python scheduler_tools.py datasets/comp01.ctt some.sol      # full score report for a solution
python make_demo.py                                         # timetables as a web page (set INSTANCE at the top)
```

## Test instances

| File | Correct result |
|---|---|
| `test_instances/tiny.ctt` | Best possible cost **11** (proven by trying every timetable) |
| `test_instances/tiny_impossible.ctt` | **No valid timetable** exists |

## Sources

- Instances and the official validator: [Docheinstein/itc2007-cct](https://github.com/Docheinstein/itc2007-cct). Our checker in `scheduler_tools.py` is our own code, verified against that validator.
- Best known costs per instance: Table 13 of Ceschia, Di Gaspero & Schaerf, *Educational Timetabling: Problems, Benchmarks, and State-of-the-Art Results* (2022), [arXiv:2201.07525](https://arxiv.org/pdf/2201.07525).
- Problem definition: International Timetabling Competition 2007, Track 3.