# MIP solver (Donavin)

Put all of the MIP solver's code in this folder: as many files as you need.

To plug into run_experiments.py, the folder needs one function somewhere that the
runner can call:

    solve(instance, time_limit) -> make_solution(assignments, "mip", timed_out)


