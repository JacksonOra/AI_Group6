"""
greedy_baseline.py

It places lectures one at a time and never undoes a choice, so it can get stuck.
It's here for two reasons:
    1. A baseline for the report: "how good is a naive approach?" Our CSP, SAT
       and MIP should beat it on validity and/or cost.
    2. A complete, working example of the solve(instance, time_limit) contract.

How it works:
    - Hardest courses first (fewest usable periods, then most conflicts).
    - For each lecture, try every (period, room) that breaks no hard rule, and
      pick the one with the lowest extra soft cost (a rough estimate).
    - If no legal spot is left, that lecture stays unscheduled; the checker
      then reports it as a "Lectures" hard violation.
"""

import time
from scheduler_tools import (load_instance, make_solution, check_solution,
                       all_periods, unavailable_periods, conflict_pairs)

SOLVER_NAME = "greedy baseline"


def solve(instance, time_limit):
    deadline = time.time() + time_limit
    periods = all_periods(instance)
    blocked = unavailable_periods(instance)
    rooms = instance["rooms"]

    neighbours = {c["id"]: set() for c in instance["courses"]}   # course -> conflicting courses
    for a, b in conflict_pairs(instance):
        neighbours[a].add(b)
        neighbours[b].add(a)

    # Hardest first: fewest usable periods, then most conflicts, then most lectures
    order = sorted(instance["courses"],
                   key=lambda c: (len(periods) - len(blocked[c["id"]]), -len(neighbours[c["id"]]), -c["lectures"]))

    taken = set()          # (room, day, period) already used
    busy = {}              # course -> set of (day, period) it already uses
    rooms_used = {}        # course -> set of rooms it already uses
    assignments = []

    for course in order:
        c = course["id"]
        busy[c], rooms_used[c] = set(), set()
        for _ in range(course["lectures"]):
            if time.time() > deadline:
                return make_solution(assignments, SOLVER_NAME, "solved")
            best, best_score = None, None
            for day, period in periods:
                # hard rules: availability, the course's own lectures, conflicting courses
                if (day, period) in blocked[c] or (day, period) in busy[c]:
                    continue
                if any((day, period) in busy.get(n, ()) for n in neighbours[c]):
                    continue
                for room in rooms:
                    if (room["id"], day, period) in taken:          # hard rule: room occupancy
                        continue
                    # rough soft cost of this choice
                    score = max(0, course["students"] - room["capacity"])               # room too small
                    score += 0 if room["id"] in rooms_used[c] or not rooms_used[c] else 1  # new room
                    score += 0 if any(d == day for d, p in busy[c]) else -5                # new day = good
                    if best_score is None or score < best_score:
                        best, best_score = (room["id"], day, period), score
            if best is None:
                continue                                  # stuck: this lecture stays unscheduled
            room_id, day, period = best
            taken.add(best)
            busy[c].add((day, period))
            rooms_used[c].add(room_id)
            assignments.append((c, room_id, day, period))

    return make_solution(assignments, SOLVER_NAME, "solved")


if __name__ == "__main__":
    test_instance = load_instance("test_instances/tiny.ctt")
    start = time.time()
    result = solve(test_instance, time_limit=10)
    result["runtime_sec"] = round(time.time() - start, 3)
    check_solution(test_instance, result)
