"""SAT + local search: retain the best feasible timetable found."""
from collections import defaultdict
from random import Random
from time import monotonic
from math import exp

from scheduler_tools import all_periods, unavailable_periods, WEIGHTS, make_solution
from solvers.sat.sat_solver import solve as feasible_sat


def solve(instance, time_limit=None):
    start = monotonic()
    deadline = float("inf") if time_limit is None else start + max(0, time_limit - 0.05)
    initial = feasible_sat(instance, time_limit)
    if not initial["assignments"]:
        return initial
    if monotonic() >= deadline:
        return make_solution(initial["assignments"], "sat", timed_out=True)

    # Index the timetable so a move only touches the affected courses/curricula.
    rng = Random(42)
    rows = initial["assignments"][:]
    best = rows[:]
    rooms = {r["id"]: r["capacity"] for r in instance["rooms"]}
    courses = {c["id"]: c for c in instance["courses"]}
    blocked = unavailable_periods(instance)
    cells = [(r, d, p) for d, p in all_periods(instance) for r in rooms]
    groups = defaultdict(list)
    for c, data in courses.items():
        groups[c].append(("teacher", data["teacher"]))
    for cur in instance["curricula"]:
        for c in cur["courses"]:
            groups[c].append(("curriculum", cur["id"]))

    occupancy = {}
    course_cells = defaultdict(set)
    group_periods = defaultdict(set)

    def add(i, row):
        c, r, d, p = row
        occupancy[r, d, p] = i
        course_cells[c].add((r, d, p))
        for g in groups[c]:
            group_periods[g].add((d, p))

    def remove(row):
        c, r, d, p = row
        del occupancy[r, d, p]
        course_cells[c].remove((r, d, p))
        for g in groups[c]:
            group_periods[g].remove((d, p))

    def allowed(row):
        c, r, d, p = row
        return ((r, d, p) not in occupancy and (d, p) not in blocked[c]
                and all((d, p) not in group_periods[g] for g in groups[c]))

    def cost(affected_courses, affected_groups):
        # Same four weighted penalties as scheduler_tools.evaluate.
        total = 0
        for c in affected_courses:
            info = courses[c]
            slots = course_cells[c]
            total += WEIGHTS["RoomCapacity"] * sum(
                max(0, info["students"] - rooms[r]) for r, d, p in slots)
            total += WEIGHTS["MinWorkingDays"] * max(
                0, info["min_days"] - len({d for r, d, p in slots}))
            total += WEIGHTS["RoomStability"] * max(
                0, len({r for r, d, p in slots}) - 1)
        for g in affected_groups:
            if g[0] == "curriculum":
                periods = group_periods[g]
                total += WEIGHTS["CurriculumCompactness"] * sum(
                    (d, p - 1) not in periods and (d, p + 1) not in periods
                    for d, p in periods)
        return total

    for i, row in enumerate(rows):
        add(i, row)
    current = best_cost = cost(courses, group_periods)

    # Move a lecture into an empty cell, or swap two lectures. Occasionally
    # accept a small increase to escape a local minimum (simulated annealing).
    # Keep a separate best timetable, so the returned cost never increases.
    steps = 0
    while steps < 600000 and best_cost > 0 and monotonic() < deadline:
        steps += 1
        i = rng.randrange(len(rows))
        a = rows[i]
        c, r, d, p = a
        if rng.random() < 0.5:
            target = (rng.choice(list(rooms)), d, p)
        else:
            target = rng.choice(cells)
        j = occupancy.get(target)
        if j == i:
            continue
        old = [(i, a)]
        new = [(i, (c, *target))]
        if j is not None:
            b = rows[j]
            if b[0] == c:
                continue
            old.append((j, b))
            new.append((j, (b[0], r, d, p)))
        affected = {row[0] for _, row in old}
        touched = {g for course in affected for g in groups[course]}
        before = cost(affected, touched)

        for _, row in old:
            remove(row)
        added = []
        for index, row in new:
            if not allowed(row):
                break
            add(index, row)
            added.append(row)
        if len(added) == len(new):
            delta = cost(affected, touched) - before
            # Repeated gradual cooling: early exploration, later refinement.
            temperature = 2.5 * (1 - (steps % 30000) / 30000) + 0.05
            if delta <= 0 or rng.random() < exp(-delta / temperature):
                for index, row in new:
                    rows[index] = row
                current += delta
                if current < best_cost:
                    best_cost, best = current, rows[:]
                continue
        # Reject any hard violation or unwanted cost increase; undo the move.
        for row in added:
            remove(row)
        for index, row in old:
            add(index, row)

    return make_solution(best, "sat", timed_out=monotonic() >= deadline)
