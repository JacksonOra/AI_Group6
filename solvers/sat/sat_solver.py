"""SAT feasibility solver for ITC 2007 Track 3 course timetabling."""

# Import tools for grouping variables and keeping track of time.
from collections import defaultdict
from threading import Timer
from time import monotonic

# Use the shared project functions to read timeslots and return a solution.
from scheduler_tools import all_periods, make_solution, unavailable_periods


def solve(instance, time_limit=None):
    """Return a timetable, an infeasible result, or a timeout in the shared format."""
    # Calculate when the solver should stop. If no limit is given, it can run until it finishes.
    deadline = None if time_limit is None else monotonic() + time_limit
    if deadline is not None and monotonic() >= deadline:
        return make_solution([], "sat", timed_out=True)

    # Import the SAT tools for creating rules, assigning variable IDs, and solving them.
    from pysat.card import CardEnc
    from pysat.formula import CNF, IDPool
    from pysat.solvers import Glucose4

    # Get every day and period, unavailable times, and the list of rooms.
    periods = all_periods(instance)
    blocked = unavailable_periods(instance)
    room_ids = [room["id"] for room in instance["rooms"]]
    # Find which curricula each course belongs to so their classes do not overlap.
    memberships = defaultdict(list)
    for curriculum in instance["curricula"]:
        for course_id in curriculum["courses"]:
            memberships[course_id].append(curriculum["id"])

    # Give each SAT variable a unique number and store the rules as clauses.
    ids = IDPool()
    cnf = CNF()
    # Keep track of the possible assignments and groups that cannot overlap.
    assignment_vars = {}
    teacher_slots = defaultdict(list)
    curriculum_slots = defaultdict(list)
    room_slots = defaultdict(list)

    # Go through each course and build its possible lecture times.
    for course in instance["courses"]:
        # Check the time limit while building the rules.
        if deadline is not None and monotonic() >= deadline:
            return make_solution([], "sat", timed_out=True)

        course_id = course["id"]
        course_slots = []
        # Skip any times when this course is unavailable.
        for day, period in periods:
            if (day, period) in blocked[course_id]:
                continue

            # Create a true or false variable for whether this course meets at this time.
            slot = ids.id(("slot", course_id, day, period))
            course_slots.append(slot)
            # Group courses by professor and curriculum to prevent conflicts later.
            teacher_slots[course["teacher"], day, period].append(slot)
            for curriculum_id in memberships[course_id]:
                curriculum_slots[curriculum_id, day, period].append(slot)

            # Create a possible room assignment for every room at this time.
            room_choices = []
            for room_id in room_ids:
                assignment = (course_id, room_id, day, period)
                choice = ids.id(assignment)
                assignment_vars[assignment] = choice
                room_choices.append(choice)
                room_slots[room_id, day, period].append(choice)
                # If a room is selected, the lecture must also be scheduled at this time.
                cnf.append([-choice, slot])
            # If a lecture is scheduled, it needs one room and cannot use two rooms.
            cnf.append([-slot, *room_choices])
            cnf.extend(CardEnc.atmost(room_choices, 1, vpool=ids).clauses)

        # Each course must have exactly the number of lectures required by the dataset.
        lectures = course["lectures"]
        # If there are too few available times, a valid schedule is impossible.
        if lectures > len(course_slots):
            return make_solution([], "sat")
        cnf.extend(CardEnc.equals(course_slots, lectures, vpool=ids).clauses)

    # Prevent rooms, professors, and courses in the same curriculum from overlapping.
    for groups in (room_slots, teacher_slots, curriculum_slots):
        for choices in groups.values():
            cnf.extend(CardEnc.atmost(choices, 1, vpool=ids).clauses)

    # Check how much time is left before starting the SAT solver.
    if deadline is not None and monotonic() >= deadline:
        return make_solution([], "sat", timed_out=True)

    # Pass all the rules to Glucose 4 to find a combination that satisfies them.
    with Glucose4(bootstrap_with=cnf.clauses) as solver:
        # Run normally if there is no time limit.
        if deadline is None:
            result = solver.solve()
        else:
            # Start a timer with only the time remaining after building the rules.
            remaining = deadline - monotonic()
            if remaining <= 0:
                return make_solution([], "sat", timed_out=True)
            # Stop the search if the time limit is reached.
            timer = Timer(remaining, solver.interrupt)
            timer.start()
            try:
                result = solver.solve_limited(expect_interrupt=True)
            finally:
                # Clean up the timer when the search ends so it cannot interrupt later.
                timer.cancel()
                timer.join()

        # None means the search ran out of time. False means no valid schedule exists.
        if result is None:
            return make_solution([], "sat", timed_out=True)
        if result is False:
            return make_solution([], "sat")
        # Get the true and false variables from the solution.
        model = set(solver.get_model())

    # Turn the true assignment variables into (course, room, day, period) rows.
    assignments = [row for row, variable in assignment_vars.items() if variable in model]
    # Return the timetable in the format expected by the group's checker.
    return make_solution(assignments, "sat")
