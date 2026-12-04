import os
import time

# Testing load ctt files
def load_ctt(filename):
    courses = {}
    rooms = {}
    curricula = {}
    unavailability = []

    days = 5
    periods_per_day = 6

    with open(filename, "r") as file:
        lines = file.readlines()

    section = None

    for line in lines:
        line = line.strip()

        if not line:
            continue

        if line.startswith("Days:"):
            days = int(line.split(":")[1])
            continue

        if line.startswith("Periods_per_day:"):
            periods_per_day = int(line.split(":")[1])
            continue

        if line == "COURSES:":
            section = "courses"
            continue
        elif line == "ROOMS:":
            section = "rooms"
            continue
        elif line == "CURRICULA:":
            section = "curricula"
            continue
        elif line == "UNAVAILABILITY_CONSTRAINTS:":
            section = "unavailability"
            continue
        elif line == "END.":
            break

        parts = line.split()

        if section == "courses":
            courses[parts[0]] = {
                "teacher": parts[1],
                "lectures": int(parts[2]),
                "min_days": int(parts[3]),
                "students": int(parts[4])
            }

        elif section == "rooms":
            rooms[parts[0]] = int(parts[1])

        elif section == "curricula":
            curricula[parts[0]] = parts[2:]

        elif section == "unavailability":
            unavailability.append({
                "course": parts[0],
                "day": int(parts[1]),
                "period": int(parts[2])
            })

    return courses, rooms, curricula, unavailability, days, periods_per_day

# Load a dataset and build everything the search needs
def setup(filepath):
    global courses, rooms, curricula, unavailability, days, periods_per_day
    global course_curricula, unavailable_set, lecture_list, room_list, day_numbers, periods

    (courses, rooms, curricula, unavailability, days, periods_per_day) = load_ctt(filepath)

    # Find what classes are in what curricula for later check
    course_curricula = {}

    for course in courses:
        course_curricula[course] = []

        for curriculum, members in curricula.items():
            if course in members:
                course_curricula[course].append(curriculum)


    # Convert unavailable periods into a set for easy checking.
    unavailable_set = set()

    for item in unavailability:
        unavailable_set.add((
            item["course"],
            item["day"],
            item["period"]
        ))


    # List the lectures that need to be scheduled
    lecture_list = []

    for course in courses:
        for lecture in range(courses[course]["lectures"]):
            lecture_list.append((course, lecture + 1))

    # Order lectures so most constrained ones come first.
    lecture_list.sort(
        key=lambda lecture: (
            -len(course_curricula[lecture[0]]),
            -courses[lecture[0]]["lectures"],
            -sum(1 for item in unavailability
                 if item["course"] == lecture[0])
        )
    )

    # Sort room list
    room_list = sorted(
        rooms,
        key=lambda room: rooms[room],
        reverse=True
    )

    # Find available days and periods
    day_numbers = range(days)
    periods = range(periods_per_day)


def is_valid(course, room, day, period, assignment):

    # Check course unavailability.
    if (course, day, period) in unavailable_set:
        return False

    for other_course, other in at_time.get((day, period), []):

        # Two lectures of the same course cannot overlap.
        if other_course == course and other["day"] == day and other["period"] == period:
            return False

        # Two classes cannot use the same room at the same time.
        if other["room"] == room and other["day"] == day and other["period"] == period:
            return False

        # Courses with the same teacher cannot overlap.
        if courses[other_course]["teacher"] == courses[course]["teacher"] and other["day"] == day and other["period"] == period:
            return False

        # Courses in the same curriculum cannot overlap.
        if set(course_curricula[course]) & set(course_curricula[other_course]) and other["day"] == day and other["period"] == period:
            return False

    return True




# Check if lecture meets minimum days requirement
def minimum_days_possible(assignment):

    for course in courses:

        assigned_days = set()
        assigned_count = 0

        for key, details in assignment.items():

            if key[0] == course:
                assigned_count += 1
                assigned_days.add(details["day"])

        required_days = courses[course]["min_days"]

        remaining_lectures = (
            courses[course]["lectures"] - assigned_count
        )

        # A course must be able to reach its minimum number of different days.
        if len(assigned_days) + remaining_lectures < required_days:
            return False

        # If all lectures have been assigned, verify the actual minimum days.
        if remaining_lectures == 0:
            if len(assigned_days) < required_days:
                return False

    return True


# Raised inside the search when time runs out
class TimeUp(Exception):
    pass


deadline = None
at_time = {}


# Backtrack through assignment to see if any conflicts occur
def backtrack(assignment, index=0):

    # Stop if the time limit has passed.
    if deadline is not None and time.perf_counter() > deadline:
        raise TimeUp

    # All lectures have been scheduled.
    if index == len(lecture_list):

        if minimum_days_possible(assignment):
            return assignment

        return None

    course, lecture_number = lecture_list[index]

    for room in room_list:
        for day in day_numbers:
            for period in periods:
                if is_valid(course, room, day, period, assignment):

                    assignment[(course, lecture_number)] = {
                        "room": room,
                        "day": day,
                        "period": period
                    }
                    at_time.setdefault((day, period), []).append((course, assignment[(course, lecture_number)]))

                    # Check minimum days before continuing.
                    if minimum_days_possible(assignment) and forward_check(course, assignment):

                        result = backtrack(assignment, index + 1)

                        if result is not None:
                            return result

                    # Undo assignment if it doesn't work.
                    del assignment[(course, lecture_number)]
                    at_time[(day, period)].pop()

    return None

# Forward check to see if there is a class without a valid time slot
def forward_check(course, assignment):

    for other_course, lecture_number in lecture_list:

        # Skip lectures already assigned.
        if (other_course, lecture_number) in assignment:
            continue

        # Check whether the remaining lecture has at least one option.
        found_option = False

        for room in room_list:
            for day in day_numbers:
                for period in periods:

                    if is_valid(
                        other_course,
                        room,
                        day,
                        period,
                        assignment
                    ):
                        found_option = True
                        break

                if found_option:
                    break

            if found_option:
                break

        if not found_option:
            return False

    return True


# The function the group's run_experiments.py calls
def solve(instance, time_limit):
    global deadline
    from scheduler_tools import make_solution

    setup(instance["path"])
    at_time.clear()
    deadline = None if time_limit is None else time.perf_counter() + time_limit

    try:
        solution = backtrack({})
    except TimeUp:
        return make_solution([], "csp", timed_out=True)

    if solution is None:
        return make_solution([], "csp")

    assignments = [(course, d["room"], d["day"], d["period"]) for (course, number), d in solution.items()]
    return make_solution(assignments, "csp")


if __name__ == "__main__":
    # Input what data set to schedule
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")
    ctt = input("\nEnter the dataset you want to schedule: ").strip()

    # Input example "tiny", "comp01", etc.
    filepath = os.path.join(folder, ctt + ".ctt")

    # Not Found
    if not os.path.exists(filepath):
        print("Dataset not found.")
        raise SystemExit


    # Load Dataset
    setup(filepath)

    # End of manual input 
    # ----------------------------------------------------

    # Solution + Timer
    start_time = time.perf_counter()
    solution = backtrack({})
    end_time = time.perf_counter()
    execution_time = end_time - start_time
    if solution is not None:

        #output sorted by day, period, room
        sorted_solution = sorted(
            solution.items(),
            key=lambda item: (
                item[1]["day"],
                item[1]["period"],
                item[1]["room"]
            )
        )

        #print solution
        for lecture, details in sorted_solution:

            course, lecture_number = lecture

            print(
                f"{course:<10}"
                f"{lecture_number:<2}"
                f"{details['room']:<2}"
                f"{details['day']:<2}"
                f"{details['period']}"
            )

        #time
        print(f"\nExecution Time: {execution_time:.4f} seconds")

    else:
        #If fails
        print("\nNo valid schedule could be found.")