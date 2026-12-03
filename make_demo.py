"""
make_demo.py - turn the timetables saved by run_experiments.py into a web page for demos.

Run run_experiments.py first. Then set INSTANCE below and press F5.
It opens results/<name>_demo.html in your browser: one timetable per solver,
rooms down the side, the week across the top. Pick a curriculum from the menu
to light up its courses, and hover over a lecture to see its details.
"""

import glob
import os
import webbrowser
from scheduler_tools import load_instance, load_solution, evaluate, conflict_pairs

INSTANCE = "datasets/comp01.ctt"


def colour(course_id):
    """The same course always gets the same colour."""
    return f"hsl({sum(map(ord, course_id)) * 47 % 360}, 70%, 80%)"


def timetable_html(instance, solution):
    courses = {c["id"]: c for c in instance["courses"]}
    rooms = instance["rooms"]
    days, ppd = instance["days"], instance["periods_per_day"]
    curricula_of = {c: [] for c in courses}
    for cur in instance["curricula"]:
        for c in cur["courses"]:
            curricula_of[c].append(cur["id"])

    # Lectures that break a hard rule get a red border
    cell = {}
    for course, room, day, period in solution["assignments"]:
        cell.setdefault((room, day, period), []).append(course)
    at_period = {}
    for course, room, day, period in solution["assignments"]:
        at_period.setdefault((day, period), []).append(course)
    pairs = conflict_pairs(instance)
    blocked = {(u["course"], u["day"], u["period"]) for u in instance["unavailable"]}
    bad = set()
    for (room, day, period), group in cell.items():
        if len(group) > 1:
            bad.update((c, day, period) for c in group)
    for (day, period), group in at_period.items():
        for a in group:
            for b in group:
                if (min(a, b), max(a, b)) in pairs:
                    bad.add((a, day, period))
            if (a, day, period) in blocked:
                bad.add((a, day, period))

    rows = "<tr><th></th>" + "".join(f"<th colspan={ppd}>Day {d}</th>" for d in range(days)) + "</tr>"
    rows += "<tr><th>Room</th>" + "".join(f"<th>{p}</th>" for d in range(days) for p in range(ppd)) + "</tr>"
    for r in rooms:
        rows += f"<tr><th>{r['id']} ({r['capacity']})</th>"
        for d in range(days):
            for p in range(ppd):
                inside = ""
                for c in cell.get((r["id"], d, p), []):
                    over = courses[c]["students"] > r["capacity"]
                    classes = "lec" + (" bad" if (c, d, p) in bad else "") + (" over" if over else "")
                    tip = (f"{c} | teacher {courses[c]['teacher']} | {courses[c]['students']} students, "
                           f"{r['capacity']} seats | curricula: {', '.join(curricula_of[c]) or 'none'}")
                    inside += (f"<div class='{classes}' style='background:{colour(c)}' title='{tip}' "
                               f"data-cur='{' '.join(curricula_of[c])}'>{c}</div>")
                rows += f"<td class='{'dayend' if p == ppd - 1 else ''}'>{inside}</td>"
        rows += "</tr>"
    return f"<table>{rows}</table>"


def make_demo(path):
    instance = load_instance(path)
    short = os.path.splitext(os.path.basename(path))[0]
    sections = ""
    for sol_file in sorted(glob.glob(f"results/{short}_*.sol")):
        solver = os.path.splitext(os.path.basename(sol_file))[0][len(short) + 1:]
        solution = load_solution(sol_file, solver)
        result = evaluate(instance, solution)
        verdict = "VALID" if result["valid"] else f"INVALID ({sum(result['hard'].values())} hard violations)"
        soft = ", ".join(f"{k} {v}" for k, v in result["soft"].items())
        problems = "".join(f"<li>{m[7:]}</li>" for m in result["messages"] if m.startswith("[hard]"))
        sections += (f"<h2>{solver.upper()}: {verdict}, cost {result['cost']}</h2>"
                     f"<p class='soft'>{soft}</p><ul class='hard'>{problems}</ul>"
                     f"{timetable_html(instance, solution)}")
    if not sections:
        print(f"No timetables for {short} in results/. Run run_experiments.py first.")
        return

    options = "".join(f"<option>{c['id']}</option>" for c in instance["curricula"])
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{short} timetables</title><style>
body {{ font-family: sans-serif; margin: 20px; }}
table {{ border-collapse: collapse; font-size: 11px; margin-bottom: 30px; }}
th, td {{ border: 1px solid #ddd; padding: 2px; text-align: center; min-width: 38px; }}
td.dayend {{ border-right: 3px solid #888; }}
.lec {{ border-radius: 3px; padding: 2px; margin: 1px 0; }}
.bad {{ outline: 3px solid red; }}
.over {{ border: 2px dashed #e67e00; }}
.dim {{ opacity: 0.12; }}
.soft {{ color: #555; margin-top: -10px; }}
.hard {{ color: #c00; }}
</style></head><body>
<h1>{instance['name']} ({short}): {len(instance['courses'])} courses, {len(instance['rooms'])} rooms,
{instance['days']} days x {instance['periods_per_day']} periods</h1>
<p>Highlight a curriculum: <select id="pick" onchange="pick()"><option value="">all courses</option>{options}</select>
&nbsp; <span style="outline:3px solid red">&nbsp;red&nbsp;</span> = breaks a hard rule
&nbsp; <span style="border:2px dashed #e67e00">&nbsp;dashed&nbsp;</span> = room too small</p>
{sections}
<script>
function pick() {{
  const q = document.getElementById("pick").value;
  document.querySelectorAll(".lec").forEach(el =>
    el.classList.toggle("dim", q !== "" && !el.dataset.cur.split(" ").includes(q)));
}}
</script></body></html>"""

    out = f"results/{short}_demo.html"
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("Saved", out)
    webbrowser.open("file://" + os.path.abspath(out))


if __name__ == "__main__":
    make_demo(INSTANCE)
