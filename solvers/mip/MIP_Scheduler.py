# AI Project: MIP (Mixed Integer Programming)
# Donavin S.
# AI_Group 6
# 
# This MIP algorithm is designed to schedule courses, rooms, and professors in a way that minimizes conflicts and maximizes the use of available resources. 
# The algorithm takes into account various constraints such as room capacity, course requirements, and unavailability constraints to generate an optimized schedule.


# Get the pulp library.
import pulp

import pandas as pd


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


# First sample test file.
file_path = "comp01.ctt"

# Load the data set in tiny.ctt file.
with open (file_path, "r") as file:

    # Read every line of the file.
    for line in file:

        #line = line.strip()
        print(line.strip())

#print(data[:100000])

        # Parse the lines in the .ctt file so they can be read by sections.
        if line == "COURSES":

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
        
                    unavailability_constraints[course_constraint] = {
        
                        "course constraint" : course_constraint,
                        "day constraint": day_constraint,
                        "period constraint": period_constraint
        
                    }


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

num_of_lectures = [1, 2, 3, 4]

num_of_days = [1, 2, 4]

periods_in_day = [1, 2, 3]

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

bin_decis_vars = pulp.LpVariable.dicts("Binary_Decision_Variables", (individual_course, room_name, num_of_days, num_of_lectures), lowBound=0, upBound=1, cat=pulp.LpBinary)

#integer_decis_vars = pulp.LpVariable.dicts("Integer_Decision_Variables", num_of_days, num_of_lectures, num_students_in_course, lowBound=0, cat=pulp.LpInteger)

# 3) Define the objective function for the MIP algorithm.
# The objective function should be to minimize the number of conflicts in the schedule.

# IF I want to minimize the number of conflicts in the schedule, then I need to minimize the number of courses that are scheduled at the same time.
# Use only this minimization function for now, and then add more constraints later.

# This model will handle minimizing the number of unused capacity in the schedule, and will also minimize the number of conflicts in the schedule.
model += pulp.lpSum(room_capacity[r] - enrolled_course[c] for c in individual_course for r in room_name for d in num_of_days for p in periods_in_day), "Minimize_Unused_Capacity"

# Later, create a objective function that will minimize the number of conflicts in the schedule
# Still need to LOOK at this constraint, and see if it is correct, and if it is not, then fix it.
#model += pulp.lpSum(bin_decis_vars[c, r, d, p] for c in individual_course for r in room_name for d in num_of_days for p in periods_in_day), "Minimize_Conflicts"

# 4) Define the constraints for the MIP algorithm.
# List of Constraints: room name, room capcity, required lecture number, course, unavailability constraint

# This first constraint needs to make sure that a room is not scheduled for multiple courses at the same time, and that the room is only scheduled for one course at a time.
for r in room_name:
    for d in num_of_days:
        for p in periods_in_day:
            model += pulp.Sum(bin_decis_vars[c, r, d, p] for c in individual_course) <= 1

# This second constraint needs to make sure that a course is not scheduled in multiple rooms at the same time, and that the course is only scheduled in one room at a time.
for c in individual_course:
    for d in num_of_days:
        for p in periods_in_day:
            model += pulp.Sum(bin_decis_vars[c, r, d, p] for r in room_name) <= 1

# The third constraint should be the room capacity constraint.

# This constraint makes all the sums of all the possible course and room combinations with 
# every day and period to match a unique constraint, so each one equals zero here.
for c in individual_course:
    for r in room_name:
        if num_students_in_course[c] > room_capacity[r]:
            model += pulp.lpSum(bin_decis_vars[c, r, d, p] for d in num_of_days for p in periods_in_day) == 0


# The fourth constraint needs to be the number of lectures required for the course.
for c in individual_course:
    model += pulp.lpSum(bin_decis_vars[c, r, d, p] for r in room_name for d in num_of_days for p in periods_in_day) == num_of_lectures[c]




# 5) Solve the model using the default solver.
solver = pulp.PULP_CBC_CMD(msg=True)

model.solve(solver)

print("Status:", pulp.LpStatus[model.status])


# 6) Print the results of the optimization.
# This has to have the following format:
#
# (course name, room name, how many lectures, how many days)
# this h

if model.status == pulp.LpStatusOptimal:

    # Create the name of the empty list that will hold the results of the optimization.
    optimal_results = []

    for c in individual_course:
        for p in professor_id:
            for r in room_name:
                if professor_id[(c, p, r)].varValue == 1:
                    optimal_results.append((c, r, num_of_lectures[c].varValue, num_of_days[c].varValue))

    course_schedule = pd.DataFrame(optimal_results, columns=["Course", "Room", "Number of Lectures", "Number of Days"])

    print("\nOPTIMIZED COURSE SCHEDULE:")

    print(course_schedule)

# 7) Display the optimized model by displaying the results in a .csv file, so that the user can see the results in a spreadsheet format.

    course_schedule.to_csv("optimized_course_schedule.csv", index=False)

    print("\nOPTIMIZED COURSE SCHEDULE has been exported to optimized_course_schedule.csv")

else:
    print("\nNo optimal solution found. Please check the constraints and try again.")

