# AI Project: MIP (Mixed Integer Programming)
# Donavin S.
# AI_Group 6
# 
# This MIP algorithm is designed to schedule courses, rooms, and professors in a way that minimizes conflicts and maximizes the use of available resources. 
# The algorithm takes into account various constraints such as room capacity, course requirements, and unavailability constraints to generate an optimized schedule.


# Get the pulp library.
import pulp

import pandas as pd

import time


# This section opens the comp02.ctt file, and reads it, and prints out the first 100,000 characters in it 
# (see how data looks).

# This is the layout of how the MIP algorithm will be structured, and how it will be implemented in the code. The MIP algorithm will have 4 main steps:
# 
# 1) Parse all of the sections from the file out (Courses, Rooms, Curricula, and Unavailability_Constraints)
# 
# 2) Define the MIP optimization model (Minimize scheduled conflicts in the schedule).
#
# 3) Define decision variables.
#
# 4) Define objective function (What do you want to minimize or maximize? For example, minimize the number of conflicts in the schedule, or maximize the number of courses scheduled.)
#
# 5) Define constraints (What are the rules that must be followed? For example, a course can only be scheduled in one room at a time, or an instructor can only teach one course at a time.)
#
# 6) Solve the model (Use the solver to find the optimal solution to the problem.)
# 
# 7) Print the results (Print the optimal solution to the problem, and the values of the decision variables.)
#
# 8) Have the results also print to a .csv file, so that the user can see the results in a spreadsheet format.

def run_mip(file_path, time_limit=None, show_output=False):
    
    start_time = time.time()

    #----------------------------------THIS IS THE ROOM PARSING PART--------------------------------------
    # Parse the lines in the .ctt file so they can be read by sections.
    room_name = []
    
    room_capacity = {}
    
    num_students_in_course = {}
    
    course_section = None
    
    individual_course = {}
    
    curricula = {}
    
    unavailability_constraints = {}
    
    enrolled_course = {}
    
    # Read from the file header
    days = 0
    
    periods_per_day = 0
    
    
    # Load the data set in tiny.ctt file.
    with open (file_path, "r") as file:
    
        # Read every line of the file.
        for line in file:
            
            # Moved the strip outside of print to be safe
            line = line.strip()
            if show_output:
                print(line)
    
    #print(data[:100000])
    
            # Get the days and periods per day from header
            if line.startswith("Days:"):
                days = int(line.split(":")[1])
                continue
            
            if line.startswith("Periods_per_day:"):
                periods_per_day = int(line.split(":")[1])
                continue
            
            # END. marks end of the file, needed to stop read.
            if line == "END.":
                break
    
            # Parse the lines in the .ctt file so they can be read by sections. Added ":"
            if line == "COURSES:":
    
                course_section = "courses"
                continue
    
            if line == "ROOMS:":
    
                course_section = "rooms"
                continue
                
    
            if line == "CURRICULA:":
    
                course_section = "curricula"
                continue
    
            if line == "UNAVAILABILITY_CONSTRAINTS:":
    
                course_section = "unavailability constraints"
                continue
    
            # If the room section is read on a line of the file, parse it.
            if course_section == "rooms" and line:
    
                value = line.split()
    
                # Place the room name, and the capacity size in indexes.
                room_read = value[0]
                capacity = int(value[1])
    
                # Attach the parsed room name and capacity into one phrase.
                room_name.append(room_read)
    
                # The room name and capacity are now grouped together.
                room_capacity[room_read] = capacity
    
            # If the "course" section is read on a line of the file, parse it.
            elif course_section == "courses" and line:
    
                # Parse the course section out into its individual fields/parameters.
    
                value = line.split()
    
                # Have each individual property of the course as a variable here.
                # Then, put it into a set so it can be accessed.
    
                # Place each parameter of courses into an index for a list/set.
                course_name = value[0]
                professor_id = value[1]
                num_of_lectures = int(value[2])
                num_of_days = int(value[3])
                num_students_in_course = int(value[4])
    
    
                individual_course[course_name] = { 
                
                    "name of course": course_name,
                    "professor": professor_id,
                    "number of lectures": num_of_lectures,
                    "number of days for course": num_of_days,
                    "number of students in course": num_students_in_course
                
                }
    
                # Extract the enrolled course name and number of students enrolled.
                enrolled_course[course_name] = num_students_in_course
    
            # If the "curricula" section is read on a line of the file, parse it.
            elif course_section == "curricula" and line:
    
                value = line.split()
    
                # Place each parameter of curricula into an index for a list/set.
                # [2:] Lets all other courses after parameter 3 in "curricula" be seen.
                year_number = value[0]
                course_number_per_curricula = int(value[1])
                other_courses = value[2:]
    
                curricula[year_number] = {
    
                    "curricula year" : year_number,
                    "curricula course number": course_number_per_curricula,
                    "all courses in curricula": other_courses
    
                }
    
    
            # If the "unavailability_constraint" section is read on a line of the file, parse it.
            elif course_section == "unavailability constraints" and line:
            
                        value = line.split()
            
                        # Place each parameter of unavailability constraints into an index for a list/set.
                        course_constraint = value[0]
                        day_constraint = int(value[1])
                        period_constraint = int(value[2])
                        
                        # We need to keep a list of unavialble periods since more than one is possible
                        unavailability_constraints.setdefault(course_constraint, []).append({
            
                            "course constraint" : course_constraint,
                            "day constraint": day_constraint,
                            "period constraint": period_constraint
            
                        })
    
    
    #These two lines were most likely used for testing purposes, and can be uncommented if needed to see the parsed data.
    
    #print("\nROOMS AND CAPACITY:")
    
    #for room, capacity in room_capacity.items():
     #   print(f"Room: {room}, Capacity: {capacity}")
    
    
    
    # Sets that exist in the tiny.ctt file.
    #courses = ["alg", "bio", "chem"]
    
    #professor_id = ["t1", "t2", "t3"]
    
    #rooms = ["A", "B"]
    
    #capacity = [30, 50]
    
    #curricula = ["year_1 = alg, bio"]
    
    #constraints = ["bio and chem cannot be scheduled at the same time"]
    
    
    # The days and periods per day can be read from the file
    num_of_days = list(range(days))
    
    periods_in_day = list(range(periods_per_day))
    
    # 1) Define the MIP optimization model (Minimize scheduled conflicts in the schedule).
    # Create the MIP model for the course scheduler.
    model = pulp.LpProblem("Course_Scheduler", pulp.LpMinimize)
    
    
    # 2) Create decision variables for the MIP algorithm.
    # The first decision variable should be binary variable that represents whether a course is scheduled or not. 
    # The second decision variable should be binary variable that represents whether a room is scheduled or not.
    # The third decision variable should be binary variable that represents wether a day is scheduled or not.
    # The fourth decision variable should be a binary variable that represents whether a lecture is scheduled or not.
    
    
    # Need a integer variable for the number of days that the course is taught.
    #number_of_days = pulp.LpVariable.dicts("Number_Of_Days", num_of_days, lowBound=0, upBound=None, cat=pulp.LpInteger)
    
    # x[c, r, d, p] = 1 if course c has a lecture in room r on day d, period p.
    variable_index = [(c, r, d, p) for c in individual_course for r in room_name for d in num_of_days for p in periods_in_day]
    
    bin_decis_vars = pulp.LpVariable.dicts("Binary_Decision_Variables", variable_index, lowBound=0, upBound=1, cat=pulp.LpBinary)
    
    #integer_decis_vars = pulp.LpVariable.dicts("Integer_Decision_Variables", num_of_days, num_of_lectures, num_students_in_course, lowBound=0, cat=pulp.LpInteger)
    
    # 3) Define the objective function for the MIP algorithm.
    # The objective function should be to minimize the number of conflicts in the schedule.
    
    # IF I want to minimize the number of conflicts in the schedule, then I need to minimize the number of courses that are scheduled at the same time.
    # Use only this minimization function for now, and then add more constraints later.
    
    # This model will handle minimizing the number of unused capacity in the schedule, and will also minimize the number of conflicts in the schedule.
    # In the official rules for our dataset, a room that's too small is allowed but costs 1 point. This changes the capacity constraint from hard to soft
    model += pulp.lpSum(max(0, enrolled_course[c] - room_capacity[r]) * bin_decis_vars[c, r, d, p] for c in individual_course for r in room_name for d in num_of_days for p in periods_in_day), "Minimize_Unused_Capacity"
    
    
    # 4) Define the constraints for the MIP algorithm.
    # List of Constraints: room name, room capcity, required lecture number, course, unavailability constraint
    
    # This first constraint needs to make sure that a room is not scheduled for multiple courses at the same time, and that the room is only scheduled for one course at a time.
    for r in room_name:
        for d in num_of_days:
            for p in periods_in_day:
                model += pulp.lpSum(bin_decis_vars[c, r, d, p] for c in individual_course) <= 1
    
    # This second constraint needs to make sure that a course is not scheduled in multiple rooms at the same time, and that the course is only scheduled in one room at a time.
    for c in individual_course:
        for d in num_of_days:
            for p in periods_in_day:
                model += pulp.lpSum(bin_decis_vars[c, r, d, p] for r in room_name) <= 1
    
    # The third constraint should be the room capacity constraint.
    
    # This constraint makes all the sums of all the possible course and room combinations with 
    # every day and period to match a unique constraint, so each one equals zero here.
    # for c in individual_course:
      #  for r in room_name:
       #     if num_students_in_course[c] > room_capacity[r]:
        #        model += pulp.lpSum(bin_decis_vars[c, r, d, p] for d in num_of_days for p in periods_in_day) == 0
    
    
    # The fourth constraint needs to be the number of lectures required for the course.
    for c in individual_course:
        model += pulp.lpSum(bin_decis_vars[c, r, d, p] for r in room_name for d in num_of_days for p in periods_in_day) == individual_course[c]["number of lectures"]
    
    # A constraint that was missing. A course can't have a lecture in an unavailable period
    for c in unavailability_constraints:
        for constraint in unavailability_constraints[c]:
            d = constraint["day constraint"]
            p = constraint["period constraint"]
            model += pulp.lpSum(bin_decis_vars[c, r, d, p] for r in room_name) == 0
            
    # A curriculum constraint. Courses in the same curriculum share students
    for q in curricula:
        for d in num_of_days:
            for p in periods_in_day:
                model += pulp.lpSum(bin_decis_vars[c, r, d, p] for c in curricula[q]["all courses in curricula"] for r in room_name) <= 1

    
    # A missing constraint. A professor can teach at most one lecture in a period
    for professor in set(individual_course[c]["professor"] for c in individual_course):
        for d in num_of_days:
            for p in periods_in_day:
                model += pulp.lpSum(bin_decis_vars[c, r, d, p] for c in individual_course if individual_course[c]["professor"] == professor for r in room_name) <= 1
    
    # warm start? With all the constraints, the model can have a hard time finding results. To counteract this. we solve an easier model first, and then
    # use remaining time with the full model.
    first_limit = None if time_limit is None else time_limit / 3

    model.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=first_limit))
    day_used = pulp.LpVariable.dicts("Day_Used", [(c, d) for c in individual_course for d in num_of_days], cat=pulp.LpBinary)
    missing_days = pulp.LpVariable.dicts("Missing_Days", individual_course, lowBound=0, cat=pulp.LpInteger)
    
    for c in individual_course:
        for d in num_of_days:
            model += day_used[c, d] <= pulp.lpSum(bin_decis_vars[c, r, d, p] for r in room_name for p in periods_in_day)
        model += missing_days[c] >= individual_course[c]["number of days for course"] - pulp.lpSum(day_used[c, d] for d in num_of_days)
            
    model.objective += 5 * pulp.lpSum(missing_days[c] for c in individual_course)
    
    # RoomStability: all lectures of a course should be in the same room.
    # 1 point for every extra room a course uses.
    # room_used[c, r] = 1 if course c has any lecture in room r.
    room_used = pulp.LpVariable.dicts("Room_Used", [(c, r) for c in individual_course for r in room_name], cat=pulp.LpBinary)
    
    for c in individual_course:
        for r in room_name:
            # if any lecture of c is in room r, room_used must be 1
            model += pulp.lpSum(bin_decis_vars[c, r, d, p] for d in num_of_days for p in periods_in_day) <= individual_course[c]["number of lectures"] * room_used[c, r]
    
    # Every course uses at least one room for free, so subtract one per course.
    model.objective += pulp.lpSum(room_used[c, r] for c in individual_course for r in room_name) - len(individual_course)
    
    # CurriculumCompactness: a curriculum's lectures on a day should be next to each other.
    # 2 points for every lecture with no lecture of the same curriculum right before or after it.
    # isolated[q, d, p] = 1 if curriculum q has a lone lecture on day d, period p.
    isolated = pulp.LpVariable.dicts("Isolated", [(q, d, p) for q in curricula for d in num_of_days for p in periods_in_day], cat=pulp.LpBinary)
    
    def curriculum_lectures(q, d, p):
        # Number of lectures (0 or 1) curriculum q has on day d, period p
        return pulp.lpSum(bin_decis_vars[c, r, d, p] for c in curricula[q]["all courses in curricula"] for r in room_name)
    
    for q in curricula:
        for d in num_of_days:
            for p in periods_in_day:
                neighbours = []
                if p > 0:
                    neighbours.append(curriculum_lectures(q, d, p - 1))
                if p < periods_per_day - 1:
                    neighbours.append(curriculum_lectures(q, d, p + 1))
                # isolated must be 1 if there's a lecture now and none right before or after it
                model += isolated[q, d, p] >= curriculum_lectures(q, d, p) - pulp.lpSum(neighbours)
    
    model.objective += 2 * pulp.lpSum(isolated[q, d, p] for q in curricula for d in num_of_days for p in periods_in_day)

    
    
    # 5) Solve the model using the default solver.
    # changed because of warm start
    second_limit = None if time_limit is None else max(1, time_limit - (time.time() - start_time))
    
    solver = pulp.PULP_CBC_CMD(msg=show_output, timeLimit=second_limit, warmStart=True)
    
    model.solve(solver)
    
    status = pulp.LpSolution[model.sol_status]

    timed_out = model.sol_status not in (pulp.LpSolutionOptimal, pulp.LpSolutionInfeasible)

    optimal_results = []

    if model.sol_status in (pulp.LpSolutionOptimal, pulp.LpSolutionIntegerFeasible):

        # Every decision variable that the solver set to 1 is one lecture: (course, room, day, period).
        # This is the same format as our shared solution format and the official .sol files.
        for (c, r, d, p), variable in bin_decis_vars.items():
            if variable.varValue is not None and variable.varValue > 0.5:
                optimal_results.append((c, r, d, p))

    return status, timed_out, optimal_results


# ADDED: the function the group's run_experiments.py calls. It takes the instance dict
# from scheduler_tools.load_instance and returns the shared solution format.
def solve(instance, time_limit):
    
    from scheduler_tools import make_solution
    
    status, timed_out, optimal_results = run_mip(instance["path"], time_limit)
    
    return make_solution(optimal_results, "mip", timed_out=timed_out)

if __name__ == "__main__":

    file_path = "comp01.ctt"

    status, timed_out, optimal_results = run_mip(file_path, time_limit=60, show_output=True)

    print("Status:", status)

    if optimal_results:

        course_schedule = pd.DataFrame(optimal_results, columns=["Course", "Room", "Day", "Period"])

        print("\nOPTIMIZED COURSE SCHEDULE:")

        print(course_schedule)

        course_schedule.to_csv("optimized_course_schedule.csv", index=False)

        print("\nOPTIMIZED COURSE SCHEDULE has been exported to optimized_course_schedule.csv")

        try:
            from scheduler_tools import load_instance, make_solution, check_solution
            check_solution(load_instance(file_path), make_solution(optimal_results, "mip", timed_out=timed_out))
        except ImportError:
            print("(Put scheduler_tools.py in this folder to check the schedule against the official rules.)")

    else:
        print("\nNo optimal solution found. Please check the constraints and try again.")
