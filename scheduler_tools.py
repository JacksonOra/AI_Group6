"""
scheduler_tools.py - shared code for our ITC 2007 course timetabling project.

Everyone imports from this file. It does four jobs:
    1. load_instance(path)        read a .ctt dataset file into a Python dict
    2. make_solution(...)         build a solution in our shared format
       save_solution / load_solution   write/read the official .sol file format
    3. evaluate / check_solution  score a solution EXACTLY like the official
                                  ITC 2007 validator (hard violations + soft cost)
    4. summarize / print_timetable    look at instances and schedules

Run it from a terminal (or Spyder's console with %run):
    python scheduler_tools.py datasets/comp01.ctt                  -> summary of the instance
    python scheduler_tools.py datasets/comp01.ctt my_solution.sol  -> score a solution file
   
=============================================================================
Each course has several LECTURES per week. Give every lecture a PERIOD
(a day + a timeslot in that day) and a ROOM.

Hard rules - any violation makes the timetable invalid:
    Lectures       every lecture is scheduled; a course's lectures are in different periods
    RoomOccupancy  at most one lecture per room per period
    Conflicts      courses in the same curriculum, or with the same teacher,
                   never have lectures in the same period
    Availability   no lecture in a period listed as unavailable for its course

Soft rules - allowed, but each costs points (lower total = better timetable):
    RoomCapacity           1 point per student above the room's capacity, per lecture
    MinWorkingDays         5 points per day below the course's minimum number of days
    CurriculumCompactness  2 points per curriculum lecture with no other lecture of that
                           curriculum right before or after it on the same day
    RoomStability          1 point per extra room a course uses (beyond the first)


INSTANCE - what load_instance("datasets/comp01.ctt") returns (a plain dict)
=============================================================================
{
  "name": "Fis0506-1",
  "days": 5,                       # days are numbered 0 .. days-1
  "periods_per_day": 6,            # timeslots are numbered 0 .. periods_per_day-1
  "courses": [{"id": "c0001", "teacher": "t000", "lectures": 6,
               "min_days": 4, "students": 130}, ...],
  "rooms": [{"id": "B", "capacity": 200}, ...],
  "curricula": [{"id": "q000", "courses": ["c0001", "c0002", "c0004", "c0005"]}, ...],
  "unavailable": [{"course": "c0001", "day": 4, "period": 0}, ...]
}

SOLUTION - what your solve() returns (build it with make_solution)
=============================================================================
{
  "solver": "csp",
  "timed_out": False,       # True if the solver stopped because it ran out of time
  "runtime_sec": 12.3,      # filled in by run_experiments.py
  "assignments": [          # ONE entry per lecture: (course, room, day, period)
    ("c0001", "B", 0, 3),
    ("c0001", "B", 1, 1),
    ...
  ]
}
Each assignment is exactly one line of the official .sol file format:
    c0001 B 0 3

What the assignments + timed_out pair means:
    timetable,  timed_out=False   finished; here's the timetable (the checker decides if it's valid)
    timetable,  timed_out=True    ran out of time; here's the best timetable so far
    [],         timed_out=True    ran out of time with nothing to show
    [],         timed_out=False   finished and found nothing: no valid timetable exists
"""

import sys

# Official ITC 2007 weights for the soft rules
WEIGHTS = {"RoomCapacity": 1, "MinWorkingDays": 5, "CurriculumCompactness": 2, "RoomStability": 1}


# ===========================================================================
# 1. LOADING INSTANCES (.ctt files)
# ===========================================================================

def load_instance(path):
    """Read an ITC 2007 .ctt file into a dict (format at the top of this file)."""
    with open(path) as f:
        lines = [line.strip() for line in f if line.strip()]   # drop blank lines

    # Header: "Name: Fis0506-1", "Courses: 30", ... up to the "COURSES:" line
    header = {}
    i = 0
    while lines[i] != "COURSES:":
        key, value = lines[i].split(":", 1)
        header[key.strip()] = value.strip()
        i += 1

    def read_section(title, count):
        """Check the section title, then return its next `count` lines split into words."""
        nonlocal i
        if lines[i] != title:
            raise ValueError(f"{path}: expected '{title}' but found '{lines[i]}'")
        rows = [lines[i + 1 + k].split() for k in range(count)]
        i += 1 + count
        return rows

    courses = [{"id": w[0], "teacher": w[1], "lectures": int(w[2]),
                "min_days": int(w[3]), "students": int(w[4])}
               for w in read_section("COURSES:", int(header["Courses"]))]
    rooms = [{"id": w[0], "capacity": int(w[1])}
             for w in read_section("ROOMS:", int(header["Rooms"]))]
    curricula = [{"id": w[0], "courses": w[2:2 + int(w[1])]}
                 for w in read_section("CURRICULA:", int(header["Curricula"]))]
    unavailable = [{"course": w[0], "day": int(w[1]), "period": int(w[2])}
                   for w in read_section("UNAVAILABILITY_CONSTRAINTS:", int(header["Constraints"]))]

    return {"name": header["Name"], "path": path, "days": int(header["Days"]),
            "periods_per_day": int(header["Periods_per_day"]),
            "courses": courses, "rooms": rooms, "curricula": curricula,
            "unavailable": unavailable}


# ===========================================================================
# 2. HELPERS EVERY SOLVER NEEDS
# ===========================================================================

def all_periods(instance):
    """Every period as a (day, period) pair: [(0, 0), (0, 1), ..., (days-1, periods_per_day-1)]."""
    return [(d, p) for d in range(instance["days"]) for p in range(instance["periods_per_day"])]


def unavailable_periods(instance):
    """{course_id: set of (day, period) the course can NOT use}. Every course is a key."""
    blocked = {c["id"]: set() for c in instance["courses"]}
    for u in instance["unavailable"]:
        blocked[u["course"]].add((u["day"], u["period"]))
    return blocked


def conflict_pairs(instance):
    """Set of (course_a, course_b) pairs, a < b, that can't share a period:
    same teacher, or together in at least one curriculum."""
    pairs = set()
    def add(a, b):
        if a != b:
            pairs.add((min(a, b), max(a, b)))
    courses = instance["courses"]
    for i in range(len(courses)):
        for j in range(i + 1, len(courses)):
            if courses[i]["teacher"] == courses[j]["teacher"]:
                add(courses[i]["id"], courses[j]["id"])
    for cur in instance["curricula"]:
        for i in range(len(cur["courses"])):
            for j in range(i + 1, len(cur["courses"])):
                add(cur["courses"][i], cur["courses"][j])
    return pairs


# ===========================================================================
# 3. SOLUTIONS
# ===========================================================================

def make_solution(assignments, solver, timed_out=False):
    """Build a solution in the shared format.

    assignments: list of (course_id, room_id, day, period), ONE per lecture.
                 Use [] if you have no timetable.
    solver:      your solver's name, e.g. "csp"
    timed_out:   True if you stopped because you ran out of time
    """
    if not isinstance(timed_out, bool):
        raise TypeError(f"timed_out must be True or False, got {timed_out!r} "
                        f"(the old status words like 'solved' are no longer used)")
        
    clean = []
    for a in assignments:
        if len(a) != 4:
            raise ValueError(f"each assignment must be (course, room, day, period), got {a!r}")
        clean.append((str(a[0]), str(a[1]), int(a[2]), int(a[3])))
    return {"solver": solver, "timed_out": timed_out, "runtime_sec": None, "assignments": clean}


def outcome(solution):
    """One-line description of what a solver handed back (see the table at the top)."""
    if solution["assignments"]:
        return "timetable (timed out)" if solution["timed_out"] else "timetable"
    return "timed out, nothing" if solution["timed_out"] else "says none exists"


def save_solution(solution, path):
    """Write the assignments in the official .sol format (one 'course room day period' per line).
    Files written this way can also be checked by the official C++ validator."""
    with open(path, "w") as f:
        for course, room, day, period in solution["assignments"]:
            f.write(f"{course} {room} {day} {period}\n")


def load_solution(path, solver="from file"):
    """Read a .sol file back into a solution dict."""
    assignments = []
    with open(path) as f:
        for line in f:
            words = line.split()
            if len(words) == 4:
                assignments.append((words[0], words[1], int(words[2]), int(words[3])))
    return make_solution(assignments, solver)


# ===========================================================================
# 4. THE CHECKER - same rules and counting as the official ITC 2007 validator
# ===========================================================================

def evaluate(instance, solution):
    """Score a solution. Returns a dict:
        valid     True if there are no hard violations
        hard      {"Lectures": n, "RoomOccupancy": n, "Conflicts": n, "Availability": n}
        soft      {"RoomCapacity": pts, "MinWorkingDays": pts, "CurriculumCompactness": pts,
                   "RoomStability": pts}    (already multiplied by the official weights)
        cost      total soft points (what the competition ranks by)
        messages  list of plain-English descriptions of every problem
    """
    courses = {c["id"]: c for c in instance["courses"]}
    capacity = {r["id"]: r["capacity"] for r in instance["rooms"]}
    days, ppd = instance["days"], instance["periods_per_day"]
    blocked = unavailable_periods(instance)
    messages = []

    # Read the assignments the way the official validator does: entries with an
    # unknown course/room/day/period, or a second lecture of the same course in
    # the same period, are skipped (and the missing lecture is then counted below).
    room_of = {}                                       # (course, day, period) -> room
    for course, room, day, period in solution["assignments"]:
        if course not in courses or room not in capacity or not (0 <= day < days) or not (0 <= period < ppd):
            messages.append(f"[skipped] unknown course/room/day/period: {course} {room} {day} {period}")
        elif (course, day, period) in room_of:
            messages.append(f"[skipped] {course} already has a lecture at day {day}, period {period}")
        else:
            room_of[(course, day, period)] = room

    hard = {"Lectures": 0, "RoomOccupancy": 0, "Conflicts": 0, "Availability": 0}
    soft = {"RoomCapacity": 0, "MinWorkingDays": 0, "CurriculumCompactness": 0, "RoomStability": 0}

    # Group the lectures per course: course -> list of (day, period, room)
    lectures_of = {c: [] for c in courses}
    for (course, day, period), room in room_of.items():
        lectures_of[course].append((day, period, room))

    for c, lectures in lectures_of.items():
        course = courses[c]
        # Lectures (hard): right number of lectures
        if len(lectures) != course["lectures"]:
            hard["Lectures"] += abs(course["lectures"] - len(lectures))
            messages.append(f"[hard] {c} has {len(lectures)} lectures, needs {course['lectures']}")
        for day, period, room in lectures:
            # Availability (hard)
            if (day, period) in blocked[c]:
                hard["Availability"] += 1
                messages.append(f"[hard] {c} has a lecture at unavailable day {day}, period {period}")
            # RoomCapacity (soft): 1 point per student over capacity
            if course["students"] > capacity[room]:
                soft["RoomCapacity"] += course["students"] - capacity[room]
                messages.append(f"[soft] {c} has {course['students']} students in room {room} "
                                f"({capacity[room]} seats) at day {day}, period {period}")
        # MinWorkingDays (soft): 5 points per missing day
        used_days = len({day for day, period, room in lectures})
        if used_days < course["min_days"]:
            soft["MinWorkingDays"] += WEIGHTS["MinWorkingDays"] * (course["min_days"] - used_days)
            messages.append(f"[soft] {c} is spread over {used_days} days, minimum is {course['min_days']}")
        # RoomStability (soft): 1 point per extra room
        used_rooms = len({room for day, period, room in lectures})
        if used_rooms > 1:
            soft["RoomStability"] += WEIGHTS["RoomStability"] * (used_rooms - 1)
            messages.append(f"[soft] {c} uses {used_rooms} different rooms")

    # RoomOccupancy (hard): each extra lecture in the same room and period
    in_room = {}                                       # (room, day, period) -> list of courses
    for (course, day, period), room in room_of.items():
        in_room.setdefault((room, day, period), []).append(course)
    for (room, day, period), group in in_room.items():
        if len(group) > 1:
            hard["RoomOccupancy"] += len(group) - 1
            messages.append(f"[hard] room {room} has {len(group)} lectures at day {day}, period {period}: "
                            + ", ".join(sorted(group)))

    # Conflicts (hard): each conflicting pair with lectures in the same period
    for a, b in sorted(conflict_pairs(instance)):
        for day, period in all_periods(instance):
            if (a, day, period) in room_of and (b, day, period) in room_of:
                hard["Conflicts"] += 1
                messages.append(f"[hard] {a} and {b} conflict but both have a lecture at day {day}, period {period}")

    # CurriculumCompactness (soft): curriculum lectures with no neighbour on the same day
    for cur in instance["curricula"]:
        members = set(cur["courses"])
        count = {}                                     # (day, period) -> lectures of this curriculum
        for (course, day, period) in room_of:
            if course in members:
                count[(day, period)] = count.get((day, period), 0) + 1
        for (day, period), n in count.items():
            if (day, period - 1) not in count and (day, period + 1) not in count:
                soft["CurriculumCompactness"] += WEIGHTS["CurriculumCompactness"] * n
                messages.append(f"[soft] curriculum {cur['id']} has an isolated lecture at day {day}, period {period}")

    return {"valid": sum(hard.values()) == 0, "hard": hard, "soft": soft,
            "cost": sum(soft.values()), "messages": messages}


def check_solution(instance, solution, max_messages=10):
    """Print a short report of evaluate(). Returns the evaluate() result."""
    result = evaluate(instance, solution)
    print(f"\n--- {solution['solver']} on {instance['name']} | {outcome(solution)}"
          f" | runtime: {solution['runtime_sec']} s ---")
    if not solution["assignments"]:
        print("  No timetable to check.")
        return result
    print(f"  {'VALID' if result['valid'] else 'INVALID'}   hard violations: {sum(result['hard'].values())}"
          f"   cost: {result['cost']}")
    print("  hard:", result["hard"])
    print("  soft:", result["soft"])
    for m in result["messages"][:max_messages]:
        print("   ", m)
    if len(result["messages"]) > max_messages:
        print(f"    ... and {len(result['messages']) - max_messages} more")
    return result


# ===========================================================================
# 5. LOOKING AT INSTANCES AND TIMETABLES
# ===========================================================================

def summarize(instance):
    """Print the size of an instance (useful for the report's instance table)."""
    n_lectures = sum(c["lectures"] for c in instance["courses"])
    n_periods = instance["days"] * instance["periods_per_day"]
    slots = n_periods * len(instance["rooms"])
    print(f"{instance['name']}: {len(instance['courses'])} courses, {n_lectures} lectures, "
          f"{len(instance['rooms'])} rooms, {instance['days']} days x {instance['periods_per_day']} "
          f"periods = {n_periods} periods, {len(instance['curricula'])} curricula, "
          f"{len(instance['unavailable'])} unavailability constraints")
    print(f"  room-period slots used: {n_lectures}/{slots} ({100 * n_lectures / slots:.0f}%), "
          f"conflicting course pairs: {len(conflict_pairs(instance))}")


def print_timetable(instance, solution, curriculum_id):
    """Print one curriculum's week as a grid: rows = periods, columns = days."""
    members = set(next(c["courses"] for c in instance["curricula"] if c["id"] == curriculum_id))
    cell = {}
    for course, room, day, period in solution["assignments"]:
        if course in members:
            cell.setdefault((day, period), []).append(f"{course}@{room}")
    width = 14
    print(f"\nCurriculum {curriculum_id}")
    print("period".ljust(8) + "".join(f"day {d}".ljust(width) for d in range(instance["days"])))
    for p in range(instance["periods_per_day"]):
        row = str(p).ljust(8)
        for d in range(instance["days"]):
            row += ", ".join(cell.get((d, p), ["-"])).ljust(width)
        print(row)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        summarize(load_instance(sys.argv[1]))
    elif len(sys.argv) == 3:
        inst = load_instance(sys.argv[1])
        check_solution(inst, load_solution(sys.argv[2]), max_messages=50)
    else:
        print("usage: python scheduler_tools.py <instance.ctt> [solution.sol]")