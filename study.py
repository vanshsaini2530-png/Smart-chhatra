import csv
import os
import sys
from datetime import date, datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from utils import get_choice, get_date, get_float, get_int

TASK_FILE = os.path.join(BASE_DIR, "study_tasks.csv")
HISTORY_FILE = os.path.join(BASE_DIR, "study_history.csv")

TASK_FIELDS = ["title", "subject", "due", "priority", "hours"]
HISTORY_FIELDS = TASK_FIELDS + ["completed_on"]

PRIORITY_POINTS = {"high": 3, "medium": 2, "low": 1}
DAILY_STUDY_HOURS = 5
DAY_END_HOUR = 23
MAX_DAYS_AHEAD = 365


def to_date(text):
    return datetime.strptime(str(text).strip(), "%d-%m-%Y").date()


def date_text(d):
    return d.strftime("%d-%m-%Y")


def now_text():
    return datetime.now().strftime("%A %d-%m-%Y, %I:%M %p")


def days_left(task):
    return (to_date(task["due"]) - date.today()).days


def day_word(n):
    return "day" if n == 1 else "days"


def left_text(days):
    if days < 0:
        return f"{-days} {day_word(-days)} overdue"
    if days == 0:
        return "Due today"
    if days == 1:
        return "Tomorrow"
    return f"{days} days"


def due_key(task):
    return to_date(task["due"])


def hours_left_today():
    now = datetime.now()
    left = DAY_END_HOUR - (now.hour + now.minute / 60)
    return max(0, min(DAILY_STUDY_HOURS, left))


def validate_title_value(raw_title):
    text = " ".join(str(raw_title).split())
    if text == "":
        return False, "The title cannot be empty.", ""
    if len(text) > 40:
        return False, "Title is too long. Keep it under 40 characters.", ""
    return True, "", text


def validate_subject_value(raw_subject):
    text = " ".join(str(raw_subject).split())
    letters = 0
    digits = 0
    for ch in text:
        if ch.isalpha():
            letters += 1
        elif ch.isdigit():
            digits += 1
    if text == "":
        return False, "The subject cannot be empty.", ""
    if len(text) > 20:
        return False, "Subject is too long. Keep it under 20 characters.", ""
    if not text.replace(" ", "").isalnum():
        return False, "Use only letters, numbers and spaces. Dates and symbols are not allowed.", ""
    if letters < digits:
        return False, "A subject should be mostly letters, like Maths or Physics 2.", ""
    return True, "", text


def validate_future_date_value(raw_date):
    try:
        parsed = datetime.strptime(str(raw_date).strip(), "%d-%m-%Y").date()
    except ValueError:
        return False, "Wrong date. Use dd-mm-yyyy, for example 20-11-2026.", ""
    days = (parsed - date.today()).days
    if days < 0:
        return False, f"That date has already passed. Today is {date_text(date.today())}.", ""
    if days > MAX_DAYS_AHEAD:
        return False, "That is more than a year away. Enter a nearer date.", ""
    return True, "", date_text(parsed)


def get_title(prompt):
    while True:
        ok, msg, val = validate_title_value(input(prompt))
        if ok:
            return val
        print(msg)


def get_subject(prompt):
    while True:
        ok, msg, val = validate_subject_value(input(prompt))
        if ok:
            return val
        print(msg)


def get_future_date(prompt):
    while True:
        ok, msg, val = validate_future_date_value(get_date(prompt))
        if ok:
            return val
        print(msg)


def match_subject(name, known_tasks):
    for t in known_tasks:
        if t["subject"].lower() == name.lower():
            return t["subject"]
    if name.islower() or name.isupper():
        return name.title()
    return name


def read_rows(file_name, fields):
    rows = []
    skipped = 0
    try:
        with open(file_name, "r", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("done") == "True":
                    continue
                try:
                    clean = {}
                    for name in fields:
                        if row.get(name) is None:
                            raise ValueError("missing value")
                        clean[name] = row[name]
                    clean["hours"] = float(clean["hours"])
                    to_date(clean["due"])
                    if clean["priority"] not in PRIORITY_POINTS:
                        raise ValueError("bad priority")
                    if not (0 < clean["hours"] <= 24):
                        raise ValueError("bad hours")
                    if "completed_on" in clean:
                        to_date(clean["completed_on"])
                    rows.append(clean)
                except (KeyError, ValueError, TypeError):
                    skipped += 1
    except FileNotFoundError:
        pass
    if skipped > 0:
        print("Note:", skipped, "damaged row(s) in", os.path.basename(file_name), "were skipped.")
    return rows


def write_rows(file_name, fields, rows):
    os.makedirs(os.path.dirname(file_name), exist_ok=True)
    with open(file_name, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_tasks():
    tasks = read_rows(TASK_FILE, TASK_FIELDS)
    tasks.sort(key=due_key)
    return tasks


def save_tasks(tasks):
    write_rows(TASK_FILE, TASK_FIELDS, tasks)


def load_history():
    return read_rows(HISTORY_FILE, HISTORY_FIELDS)


def save_history(history):
    write_rows(HISTORY_FILE, HISTORY_FIELDS, history)


def workload_rows(tasks):
    today = date.today()
    hours_by_day = {}
    for t in tasks:
        day = max(to_date(t["due"]), today)
        hours_by_day[day] = hours_by_day.get(day, 0) + t["hours"]

    rows = []
    running_total = 0
    today_hours = hours_left_today()
    for day in sorted(hours_by_day):
        running_total += hours_by_day[day]
        days_ahead = (day - today).days
        capacity = today_hours + days_ahead * DAILY_STUDY_HOURS
        if capacity <= 0 or running_total > capacity:
            status = "OVERLOADED"
        elif running_total > 0.8 * capacity:
            status = "TIGHT"
        else:
            status = "OK"
        rows.append(
            {
                "day": day,
                "days_ahead": days_ahead,
                "work": running_total,
                "capacity": capacity,
                "status": status,
            }
        )
    return rows


def urgency_score(task):
    left = days_left(task)
    points = PRIORITY_POINTS[task["priority"]]
    if left < 0:
        return 100 + points * (-left)
    time_pressure = 1 / (left + 1)
    effort_pressure = min(1, task["hours"] / ((left + 1) * DAILY_STUDY_HOURS))
    return points * (time_pressure + effort_pressure) * 10


def move_order(task):
    return (PRIORITY_POINTS[task["priority"]], -task["hours"])


def get_stats(all_stats, subject):
    key = subject.strip().lower()
    display_name = subject.title() if (subject.islower() or subject.isupper()) else subject
    if key not in all_stats:
        all_stats[key] = {
            "name": display_name,
            "pending": 0,
            "overdue": 0,
            "soon_hours": 0.0,
            "completed": 0,
            "late": 0,
        }
    return all_stats[key]


def get_score(row):
    return row["score"]


def get_name(row):
    return row["name"].lower()


# ---------- pure helper functions for Streamlit / external callers ----------

def add_task_record(title, subject, due_str, priority, hours):
    ok_t, msg_t, clean_title = validate_title_value(title)
    if not ok_t:
        return False, msg_t, None

    ok_s, msg_s, clean_subject = validate_subject_value(subject)
    if not ok_s:
        return False, msg_s, None

    ok_d, msg_d, clean_due = validate_future_date_value(due_str)
    if not ok_d:
        return False, msg_d, None

    prio = str(priority).strip().lower()
    if prio not in PRIORITY_POINTS:
        return False, "Priority must be high, medium, or low.", None

    try:
        hrs = float(hours)
    except (TypeError, ValueError):
        return False, "Estimated hours must be a valid number.", None

    if not (0.5 <= hrs <= 24):
        return False, "Estimated hours must be between 0.5 and 24.", None

    tasks = load_tasks()
    history = load_history()
    matched_subject = match_subject(clean_subject, tasks + history)
    task = {
        "title": clean_title,
        "subject": matched_subject,
        "due": clean_due,
        "priority": prio,
        "hours": hrs,
    }
    tasks.append(task)
    tasks.sort(key=due_key)
    save_tasks(tasks)

    overloaded = any(r["status"] == "OVERLOADED" for r in workload_rows(tasks))
    return True, "Task added.", {"task": task, "overloaded": overloaded}


def complete_task_record(index_one_based):
    tasks = load_tasks()
    if not (1 <= index_one_based <= len(tasks)):
        return False, "Invalid task selection.", None

    task = tasks.pop(index_one_based - 1)
    task["completed_on"] = date_text(date.today())
    history = load_history()
    history.append(task)
    save_history(history)
    save_tasks(tasks)

    late = (date.today() - to_date(task["due"])).days
    if late > 0:
        msg = f"Done, but {late} {day_word(late)} after the deadline. Saved to history."
    else:
        msg = "Done, on time. Saved to history."
    return True, msg, task


def delete_task_record(index_one_based):
    tasks = load_tasks()
    if not (1 <= index_one_based <= len(tasks)):
        return False, "Invalid task selection.", None

    removed = tasks.pop(index_one_based - 1)
    save_tasks(tasks)
    return True, f"Deleted '{removed['title']}'.", removed


def get_ranked_tasks(tasks=None):
    items = load_tasks() if tasks is None else list(tasks)
    ranked = sorted(items, key=urgency_score, reverse=True)
    return [
        {
            "rank": idx,
            "title": t["title"],
            "subject": t["subject"],
            "due": t["due"],
            "days_left": days_left(t),
            "time_left": left_text(days_left(t)),
            "priority": t["priority"],
            "hours": t["hours"],
            "score": round(urgency_score(t)),
        }
        for idx, t in enumerate(ranked, start=1)
    ]


def get_workload_summary(tasks=None):
    items = load_tasks() if tasks is None else list(tasks)
    if not items:
        return {"rows": [], "overloaded": False, "first_bad": None, "suggestion": None}

    raw_rows = workload_rows(items)
    formatted_rows = []
    first_bad_raw = None

    for r in raw_rows:
        if r["capacity"] <= 0:
            load_pct = "no time"
        else:
            load_pct = f"{round(r['work'] * 100 / r['capacity'])}%"
        formatted_rows.append(
            {
                "deadline": date_text(r["day"]),
                "when": left_text(r["days_ahead"]),
                "days_ahead": r["days_ahead"],
                "work_hours": round(r["work"], 1),
                "capacity_hours": round(r["capacity"], 1),
                "load": load_pct,
                "status": r["status"],
            }
        )
        if r["status"] == "OVERLOADED" and first_bad_raw is None:
            first_bad_raw = r

    if first_bad_raw is None:
        return {
            "rows": formatted_rows,
            "overloaded": False,
            "first_bad": None,
            "suggestion": None,
        }

    short = round(first_bad_raw["work"] - first_bad_raw["capacity"], 1)
    per_day = round(first_bad_raw["work"] / (first_bad_raw["days_ahead"] + 1), 1)
    candidates = [
        t for t in items if max(to_date(t["due"]), date.today()) <= first_bad_raw["day"]
    ]
    candidates.sort(key=move_order)
    pick = candidates[0]

    return {
        "rows": formatted_rows,
        "overloaded": True,
        "first_bad": {
            "deadline": date_text(first_bad_raw["day"]),
            "work_hours": round(first_bad_raw["work"], 1),
            "capacity_hours": round(first_bad_raw["capacity"], 1),
            "short_hours": short,
            "needed_per_day": per_day,
        },
        "suggestion": pick,
    }


def get_weak_subjects(tasks=None):
    items = load_tasks() if tasks is None else list(tasks)
    history = load_history()
    all_stats = {}

    for t in items:
        s = get_stats(all_stats, t["subject"])
        s["pending"] += 1
        left = days_left(t)
        if left < 0:
            s["overdue"] += 1
        if left <= 7:
            s["soon_hours"] += t["hours"]

    for t in history:
        s = get_stats(all_stats, t["subject"])
        s["completed"] += 1
        if to_date(t["completed_on"]) > to_date(t["due"]):
            s["late"] += 1

    if not all_stats:
        return []

    active = sum(1 for s in all_stats.values() if s["pending"] > 0)
    week_hours = 7 * DAILY_STUDY_HOURS
    fair_share = week_hours / active if active > 0 else 1

    rows = []
    for s in all_stats.values():
        overdue_part = 45 * min(1, s["overdue"] / 2)
        late_part = 25 * s["late"] / (s["completed"] + 1)
        load_part = 30 * min(1, s["soon_hours"] / fair_share) if s["pending"] > 0 else 0
        score = round(overdue_part + late_part + load_part)

        if score >= 40:
            status = "WEAK"
        elif score >= 20:
            status = "WATCH"
        else:
            status = "OK"

        reasons = []
        if s["overdue"] > 0:
            reasons.append(f"{s['overdue']} overdue")
        if s["late"] > 0:
            reasons.append(f"{s['late']} of {s['completed']} finished late")
        if s["soon_hours"] > 0:
            reasons.append(f"{round(s['soon_hours'], 1):g}h due within 7 days")
        if not reasons:
            reasons.append("nothing worrying")

        rows.append(
            {
                "name": s["name"],
                "score": score,
                "status": status,
                "why": ", ".join(reasons),
            }
        )

    rows.sort(key=get_name)
    rows.sort(key=get_score, reverse=True)
    return rows


# ---------- CLI menu functions ----------

def show_alerts():
    tasks = load_tasks()
    print("\n" + "=" * 55)
    print("Today is", now_text())
    print("=" * 55)
    if len(tasks) == 0:
        print("You have no pending tasks.")
        return

    overdue = []
    soon = []
    for t in tasks:
        left = days_left(t)
        if left < 0:
            overdue.append(t)
        elif left <= 1:
            soon.append(t)
    overdue.sort(key=days_left)

    if len(overdue) > 0:
        print("OVERDUE TASKS (" + str(len(overdue)) + "):")
        for t in overdue:
            print(
                f"  - {t['title']} ({t['subject']}): {left_text(days_left(t))}, "
                f"{t['priority']} priority, {t['hours']:g}h"
            )
    else:
        print("No overdue tasks.")

    if len(soon) > 0:
        print("DUE TODAY OR TOMORROW:")
        for t in soon:
            print(f"  - {t['title']} ({t['subject']}): {left_text(days_left(t))}")

    print(len(tasks), "task(s) pending in total.")


def add_task(tasks):
    print("\n--- Add a task ---")
    title = get_title("Task title: ")
    subject = get_subject("Subject (letters and numbers only): ")
    subject = match_subject(subject, tasks + load_history())
    due = get_future_date("Due date (dd-mm-yyyy, today or later): ")
    priority = get_choice("Priority (high / medium / low): ", PRIORITY_POINTS)
    hours = get_float("Estimated hours needed (0.5 to 24): ", 0.5, 24)

    task = {
        "title": title,
        "subject": subject,
        "due": due,
        "priority": priority,
        "hours": hours,
    }
    tasks.append(task)
    tasks.sort(key=due_key)
    save_tasks(tasks)
    print("Task added. Deadline:", left_text(days_left(task)) + ".")

    for row in workload_rows(tasks):
        if row["status"] == "OVERLOADED":
            print(
                "Warning: your workload is now too heavy by",
                date_text(row["day"]) + ".",
                "Use option 6 for details.",
            )
            break


def view_tasks(tasks):
    if len(tasks) == 0:
        print("No pending tasks. Add one with option 1.")
        return
    print()
    print(f"{'No.':<5}{'Title':<22}{'Subject':<13}{'Due':<12}{'Time left':<17}{'Priority':<10}{'Hrs'}")
    print("-" * 82)
    total = 0
    for i, t in enumerate(tasks, start=1):
        total += t["hours"]
        print(
            f"{i:<5}{t['title'][:21]:<22}{t['subject'][:12]:<13}{t['due']:<12}"
            f"{left_text(days_left(t)):<17}{t['priority']:<10}{t['hours']:g}"
        )
    print("-" * 82)
    print(f"{len(tasks)} pending task(s), {total:g} hours of work in total.")


def mark_done(tasks):
    if len(tasks) == 0:
        print("No pending tasks.")
        return
    view_tasks(tasks)
    num = get_int("Number of the task you finished (0 to cancel): ", 0, len(tasks))
    if num == 0:
        return

    task = tasks.pop(num - 1)
    task["completed_on"] = date_text(date.today())
    history = load_history()
    history.append(task)
    save_history(history)
    save_tasks(tasks)

    late = (date.today() - to_date(task["due"])).days
    if late > 0:
        print("Done, but", late, day_word(late), "after the deadline. Saved to history.")
    else:
        print("Done, on time. Saved to history.")


def delete_task(tasks):
    if len(tasks) == 0:
        print("No pending tasks.")
        return
    view_tasks(tasks)
    num = get_int("Number of the task to delete (0 to cancel): ", 0, len(tasks))
    if num == 0:
        return
    sure = get_choice(
        "Delete '" + tasks[num - 1]["title"] + "' permanently? (yes / no): ",
        ["yes", "no"],
    )
    if sure == "yes":
        tasks.pop(num - 1)
        save_tasks(tasks)
        print("Deleted.")
    else:
        print("Cancelled.")


def view_history():
    history = load_history()
    if len(history) == 0:
        print("No completed tasks yet.")
        return
    print(f"\n{'Title':<22}{'Subject':<13}{'Due':<12}{'Done on':<12}{'Result'}")
    print("-" * 72)
    for t in history[-10:]:
        late = (to_date(t["completed_on"]) - to_date(t["due"])).days
        result = "On time" if late <= 0 else f"{late} {day_word(late)} late"
        print(
            f"{t['title'][:21]:<22}{t['subject'][:12]:<13}{t['due']:<12}"
            f"{t['completed_on']:<12}{result}"
        )
    on_time = 0
    for t in history:
        if to_date(t["completed_on"]) <= to_date(t["due"]):
            on_time += 1
    percent = round(on_time * 100 / len(history))
    print("-" * 72)
    print(f"{len(history)} completed, {on_time} on time ({percent}%).")


def show_ranked(tasks):
    if len(tasks) == 0:
        print("No pending tasks. Nothing to rank.")
        return
    ranked = sorted(tasks, key=urgency_score, reverse=True)
    print("\nTasks ranked by urgency:")
    print(f"{'Rank':<6}{'Title':<22}{'Subject':<13}{'Time left':<17}{'Priority':<10}{'Hrs':<6}{'Score'}")
    print("-" * 82)
    for rank, t in enumerate(ranked, start=1):
        print(
            f"{rank:<6}{t['title'][:21]:<22}{t['subject'][:12]:<13}"
            f"{left_text(days_left(t)):<17}{t['priority']:<10}{t['hours']:<6g}"
            f"{round(urgency_score(t))}"
        )
    print("-" * 82)
    print("Start with:", ranked[0]["title"], "(" + ranked[0]["subject"] + ")")


def check_overload(tasks):
    if len(tasks) == 0:
        print("No pending tasks, so there is no workload to check.")
        return

    rows = workload_rows(tasks)
    print(
        f"\nWorkload check (up to {DAILY_STUDY_HOURS} study hours a day, "
        f"until {DAY_END_HOUR}:00 today)"
    )
    print(f"{'Deadline':<12}{'When':<12}{'Work due by then':<19}{'Time available':<17}{'Load':<10}{'Status'}")
    print("-" * 78)
    first_bad = None
    for r in rows:
        if r["capacity"] <= 0:
            load = "no time"
        else:
            load = str(round(r["work"] * 100 / r["capacity"])) + "%"
        print(
            f"{date_text(r['day']):<12}{left_text(r['days_ahead']):<12}"
            f"{str(round(r['work'], 1)) + ' h':<19}{str(round(r['capacity'], 1)) + ' h':<17}"
            f"{load:<10}{r['status']}"
        )
        if r["status"] == "OVERLOADED" and first_bad is None:
            first_bad = r
    print("-" * 78)

    if first_bad is None:
        print("Your workload fits inside your available study time.")
        return

    short = first_bad["work"] - first_bad["capacity"]
    per_day = first_bad["work"] / (first_bad["days_ahead"] + 1)
    print(
        f"Problem: by {date_text(first_bad['day'])} you must finish "
        f"{first_bad['work']:g} hours of work but have only "
        f"{round(first_bad['capacity'], 1):g} hours of study time (short by {round(short, 1):g})."
    )
    print(f"To finish everything on time you would need about {round(per_day, 1):g} study hours a day.")

    candidates = [
        t for t in tasks if max(to_date(t["due"]), date.today()) <= first_bad["day"]
    ]
    candidates.sort(key=move_order)
    pick = candidates[0]
    print(
        f"Suggestion: ask for more time on '{pick['title']}' "
        f"({pick['priority']} priority, {pick['hours']:g}h), or reduce its hours."
    )


def weak_subjects(tasks):
    rows = get_weak_subjects(tasks)
    if not rows:
        print("No data yet. Add some tasks first.")
        return

    print("\nSubject risk (0 to 100, higher = needs more attention):")
    print(f"{'Subject':<17}{'Score':<7}{'Status':<8}Why")
    print("-" * 70)
    for r in rows:
        print(f"{r['name'][:16]:<17}{r['score']:<7}{r['status']:<8}{r['why']}")
    print("-" * 70)
    if rows[0]["status"] == "OK":
        print("All subjects look on track.")
    else:
        print("Focus on", rows[0]["name"], "first.")


def run_study():
    tasks = load_tasks()
    while True:
        print("\n===== STUDY PLANNER =====")
        print("Today:", now_text())
        print("1. Add a task")
        print("2. View pending tasks")
        print("3. Mark a task as done")
        print("4. Delete a task (entered by mistake)")
        print("5. Urgency ranking")
        print("6. Workload check")
        print("7. Weak subject finder")
        print("8. Completed tasks")
        print("9. Back to main menu")
        choice = get_int("Enter your choice (1-9): ", 1, 9)

        if choice == 1:
            add_task(tasks)
        elif choice == 2:
            view_tasks(tasks)
        elif choice == 3:
            mark_done(tasks)
        elif choice == 4:
            delete_task(tasks)
        elif choice == 5:
            show_ranked(tasks)
        elif choice == 6:
            check_overload(tasks)
        elif choice == 7:
            weak_subjects(tasks)
        elif choice == 8:
            view_history()
        else:
            break


if __name__ == "__main__":
    show_alerts()
    run_study()