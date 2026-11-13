# CSP solver (Mason)

Put all of the CSP solver's code in this folder: as many files as you need.

To plug into run_experiments.py, the folder needs one function somewhere that the
runner can call:

    solve(instance, time_limit) -> make_solution(assignments, "csp", timed_out)


