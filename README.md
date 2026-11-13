# AI Group 6: Course Scheduling

Implement a course scheduler using CSP, MIT, and MIP. Dataset from ITC 2007 International Timetabling Competition

## Where things go

```
AI_Group6/
├── scheduler_tools.py      shared code: loads instances, scores solutions like the official validator
├── run_experiments.py      runs every solver on every instance -> results/results.csv
├── greedy_baseline.py      simple reference solver to compare against
├── solvers/
│   ├── csp/                CSP solver goes here
│   ├── sat/                SAT solver goes here
│   └── mip/                MIP solver goes here
├── datasets/               the 21 competition instances, comp01.ctt to comp21.ctt
├── test_instances/         two tiny instances with known answers, for debugging
└── results/                run output (ignored by git, so it stays empty in the repo)
```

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
```

## Test instances

| File | Correct result |
|---|---|
| `test_instances/tiny.ctt` | Best possible cost **11** (proven by trying every timetable) |
| `test_instances/tiny_impossible.ctt` | **No valid timetable** exists |

## Sources

- Instances and the official validator: [Docheinstein/itc2007-cct](https://github.com/Docheinstein/itc2007-cct).
- Best known costs per instance: Table 13 of Ceschia, Di Gaspero & Schaerf, *Educational Timetabling: Problems, Benchmarks, and State-of-the-Art Results* (2022), [arXiv:2201.07525](https://arxiv.org/pdf/2201.07525).
- Problem definition: International Timetabling Competition 2007, Track 3.