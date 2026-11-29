"""
Smart Chhatra - unified Streamlit frontend
Course 2026CSAE100 - Computational Thinking and Programming

Run with:  py -m streamlit run app.py

This file only draws the user interface. All real logic stays in the backend
modules (gym.py, nutrition.py, finance.py, study.py). pandas is never used
here: tables go through show_table(), which calls st.table() and falls back
to a plain Markdown table if st.table() cannot render.
"""

import copy
import importlib
import re
import sys
import types
from datetime import date, datetime, timedelta
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------------------
# Import safety: make the backend modules importable from any working folder
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
MODULE_FOLDERS = ("gym_trainer", "nutrition_tracker", "finance_manager", "study_planner")


def setup_paths():
    folders = [ROOT] + [ROOT / name for name in MODULE_FOLDERS]
    for folder in reversed(folders):
        if folder.is_dir() and str(folder) not in sys.path:
            sys.path.insert(0, str(folder))


setup_paths()


def utils_stand_in():
    """study.py imports helpers from utils.py. Those helpers only power the
    command-line menu, so if utils.py is missing a harmless stand-in is used."""

    def cli_only(*args, **kwargs):
        raise RuntimeError("This helper is only used by the command-line menu.")

    module = types.ModuleType("utils")
    for name in ("get_choice", "get_date", "get_float", "get_int"):
        setattr(module, name, cli_only)
    module.SMART_CHHATRA_STAND_IN = True
    return module


def import_backend(name):
    """Return (module, error). Never raises, so one broken file cannot crash the app."""
    try:
        return importlib.import_module(name), None
    except ImportError as error:
        if name != "study":
            return None, error
    except Exception as error:
        return None, error

    sys.modules["utils"] = utils_stand_in()
    try:
        return importlib.import_module(name), None
    except Exception as error:
        sys.modules.pop("utils", None)
        return None, error


BACKENDS = {name: import_backend(name) for name in ("gym", "nutrition", "finance", "study")}


def study_uses_stand_in():
    return bool(getattr(sys.modules.get("utils"), "SMART_CHHATRA_STAND_IN", False))


def require_backend(name):
    module, error = BACKENDS[name]
    if module is None:
        st.error(f"Could not load `{name}.py`: {error}")
        st.info("Keep the file next to app.py (or in its module folder) and make sure it runs without errors.")
        return None
    return module


# ---------------------------------------------------------------------------
# Small shared UI helpers
# ---------------------------------------------------------------------------

PAGES = ["Home", "Gym Trainer", "Nutritionist", "Finance Manager", "Study Planner"]
PAGE_ICONS = {
    "Home": "🏠",
    "Gym Trainer": "🏋️",
    "Nutritionist": "🥗",
    "Finance Manager": "💰",
    "Study Planner": "📚",
}
WEEK_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def go_to(page):
    st.session_state["page"] = page


def centered(content, size="1rem", weight="normal", style="normal"):
    # The only HTML in this file: a one-line style used purely for centering.
    st.markdown(
        f"<div style='text-align:center; font-size:{size}; font-weight:{weight}; "
        f"font-style:{style};'>{content}</div>",
        unsafe_allow_html=True,
    )


def money(value):
    return f"₹{float(value):,.2f}"


def markdown_table(rows):
    headers = list(rows[0].keys())

    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(cell(row.get(h, "")) for h in headers) + " |")
    return "\n".join(lines)


def show_table(rows):
    """Render a list of dicts without pandas-based widgets."""
    if not rows:
        return
    try:
        st.table(rows)
    except Exception:
        st.markdown(markdown_table(rows))


def flash(area, ok, message):
    st.session_state[f"flash_{area}"] = (bool(ok), str(message))


def show_flash(area):
    item = st.session_state.pop(f"flash_{area}", None)
    if item is None:
        return
    ok, message = item
    if ok:
        st.success(message)
    else:
        st.error(message)


def form_gen(area):
    return st.session_state.setdefault(f"gen_{area}", 0)


def bump_form(area):
    st.session_state[f"gen_{area}"] = form_gen(area) + 1


# ---------------------------------------------------------------------------
# Finance state: finance.py keeps its data in a module-level dict, so each
# browser session gets its own copy that is loaded before and saved after use.
# ---------------------------------------------------------------------------

def fin_load():
    fin = BACKENDS["finance"][0]
    if fin is None:
        return
    if "finance_state" not in st.session_state:
        fin.reset_data()
        st.session_state["finance_state"] = copy.deepcopy(fin.data)
    fin.data.clear()
    fin.data.update(copy.deepcopy(st.session_state["finance_state"]))


def fin_commit():
    fin = BACKENDS["finance"][0]
    if fin is not None:
        st.session_state["finance_state"] = copy.deepcopy(fin.data)


# ---------------------------------------------------------------------------
# Sidebar + Home
# ---------------------------------------------------------------------------

def render_sidebar():
    st.sidebar.title("🎓 Smart Chhatra")
    st.sidebar.radio(
        "Go to",
        PAGES,
        key="page",
        format_func=lambda page: f"{PAGE_ICONS[page]} {page}",
    )
    st.sidebar.caption(datetime.now().strftime("%A, %d-%m-%Y"))
    failed = [name for name, (module, _) in BACKENDS.items() if module is None]
    if failed:
        st.sidebar.error("Could not load: " + ", ".join(f"{name}.py" for name in failed))


def home_study_snapshot():
    st.markdown("**📚 Study snapshot**")
    try:
        study = BACKENDS["study"][0]
        if study is None:
            raise RuntimeError("study.py could not be loaded")
        tasks = study.load_tasks()
        overdue = sum(1 for t in tasks if study.days_left(t) < 0)
        soon = sum(1 for t in tasks if 0 <= study.days_left(t) <= 1)
        hours = sum(t["hours"] for t in tasks)
        cols = st.columns(4)
        cols[0].metric("Pending", len(tasks))
        cols[1].metric("Overdue", overdue)
        cols[2].metric("Due today/tomorrow", soon)
        cols[3].metric("Hours of work", f"{hours:g}")
    except Exception as error:
        st.caption(f"Study stats unavailable ({error}).")


def home_finance_snapshot():
    st.markdown("**💰 Finance snapshot**")
    try:
        fin = BACKENDS["finance"][0]
        if fin is None:
            raise RuntimeError("finance.py could not be loaded")
        if not fin.data["month"]:
            st.caption("No savings plan yet. Open the Finance Manager to create one.")
            return
        summary = fin.get_finance_summary()
        cols = st.columns(4)
        cols[0].metric("Month", f"{summary['month']} of {fin.data['months']}")
        cols[1].metric("Saved", money(summary["saved"]))
        cols[2].metric("Spent", money(summary["spent"]))
        cols[3].metric("Remaining", money(summary["remaining"]))
    except Exception as error:
        st.caption(f"Finance stats unavailable ({error}).")


def render_home():
    centered("🎓😎", size="6rem")
    centered("Smart Chhatra", size="2.8rem", weight="700")
    centered("Be the Smart Chhatra among the confused ones", size="1.2rem", style="italic")
    st.write("")

    columns = st.columns(4)
    for column, page in zip(columns, PAGES[1:]):
        column.button(
            f"{PAGE_ICONS[page]} {page}",
            key=f"home_btn_{page}",
            on_click=go_to,
            args=(page,),
        )

    st.divider()
    now = datetime.now()
    c1, c2, c3 = st.columns(3)
    c1.metric("Today", now.strftime("%A"))
    c2.metric("Date", now.strftime("%d-%m-%Y"))
    c3.metric("Time", now.strftime("%I:%M %p"))
    home_study_snapshot()
    home_finance_snapshot()


# ---------------------------------------------------------------------------
# Gym Trainer  (gym.get_gym_session)
# ---------------------------------------------------------------------------

GENDER_CODES = {"Male": "1", "Female": "2"}
BODY_CODES = {"Overweight": "1", "Underweight": "2", "Normal weight": "3"}


def exercise_markdown(items):
    lines = []
    for item in items[1:]:
        if item.endswith(":"):
            lines.append(f"\n**{item}**\n")
        else:
            lines.append(f"- {item}")
    return "\n".join(lines)


def gym_day_block(day, exercises, cardio):
    if not exercises:
        st.info("No workout found for this day.")
        return
    st.markdown(f"**{exercises[0]}**")
    st.markdown(exercise_markdown(exercises))
    if day == "Sunday":
        st.success("Enjoy your rest day!")
    else:
        st.info(f"🏃 Cardio: {cardio}")


def render_gym():
    st.header("🏋️ Gym Trainer")
    gym = require_backend("gym")
    if gym is None:
        return

    c1, c2, c3, c4 = st.columns(4)
    gender = c1.radio("Gender", list(GENDER_CODES), key="gym_gender")
    body = c2.selectbox("Body type", list(BODY_CODES), key="gym_body")
    day = c3.selectbox("Day", WEEK_DAYS, index=datetime.now().weekday(), key="gym_day")
    view = c4.radio("View", ["Daily", "Weekly"], key="gym_view")

    session = gym.get_gym_session(GENDER_CODES[gender], BODY_CODES[body], target_day=day)
    if session["error"]:
        st.error(session["error"])
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("Date", session["date"])
    m2.metric("Time", session["time"])
    m3.metric("Day", session["day"])

    cardio = session["cardio"]
    if view == "Daily":
        is_today = day == datetime.now().strftime("%A")
        st.subheader("Today's workout" if is_today else f"{day}'s workout")
        gym_day_block(day, session["today_exercises"], cardio)
    else:
        st.subheader("Complete weekly plan")
        for plan_day, exercises in session["weekly_plan"].items():
            title = exercises[0] if exercises else ""
            with st.expander(f"{plan_day} - {title}", expanded=(plan_day == day)):
                gym_day_block(plan_day, exercises, cardio)

    st.subheader("💡 Training tips")
    for tip in session["tips"]:
        st.markdown(f"- {tip}")


# ---------------------------------------------------------------------------
# Nutritionist  (nutrition.get_nutrition_plan)
# ---------------------------------------------------------------------------

def download_name(name):
    base = re.sub(r"[^\w-]+", "", str(name).strip().replace(" ", "_"))[:40] or "user"
    return f"{base}_diet_plan.txt"


def show_nutrition_result(nutrition, result, name):
    status = result.get("status")
    if status == "referral":
        st.warning(result["reason"])
        if "consult" not in result["reason"].lower():
            st.caption("Please consult a doctor or registered dietitian for a personal plan.")
        return
    if status != "ok":
        st.error(result.get("reason", "Something went wrong."))
        return

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("BMI", f"{result['bmi']:.1f}")
    m2.metric("Category", result["category"])
    m3.metric("Daily calories", result["calories"])
    m4.metric("Daily protein", result["protein"])
    st.info(f"**Goal:** {result['goal']}")

    st.subheader("🗓️ Your 7-day meal plan")
    for day, meals in result["plan"].items():
        with st.expander(day, expanded=(day == "Day 1")):
            show_table([{"Meal": slot, "What to eat": text} for slot, text in meals.items()])

    if result.get("report"):
        st.download_button(
            "⬇️ Download plan (.txt)",
            data=result["report"],
            file_name=download_name(name),
            mime="text/plain",
            key="nutrition_download",
        )
    st.caption(nutrition.DISCLAIMER)


def render_nutrition():
    st.header("🥗 Nutritionist")
    nutrition = require_backend("nutrition")
    if nutrition is None:
        return

    with st.form("nutrition_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Name", key="nut_name")
        age = c2.number_input("Age (years)", min_value=5, max_value=100, value=20, step=1, key="nut_age")
        height = c1.number_input("Height (cm)", min_value=100.0, max_value=250.0, value=170.0, step=0.5, key="nut_height")
        weight = c2.number_input("Weight (kg)", min_value=25.0, max_value=300.0, value=65.0, step=0.5, key="nut_weight")
        gender = c1.selectbox("Gender", ["Male", "Female"], key="nut_gender")
        diet = c2.selectbox("Diet preference", ["Vegetarian", "Non-Vegetarian"], key="nut_diet")
        submitted = st.form_submit_button("Generate my plan")

    if submitted:
        try:
            result = nutrition.get_nutrition_plan(name, int(age), height, weight, gender, diet)
        except Exception as error:
            result = {"status": "error", "reason": f"Could not build the plan: {error}"}
        st.session_state["nutrition_result"] = {"result": result, "name": name}

    saved = st.session_state.get("nutrition_result")
    if saved is None:
        st.info("Fill in your details and press **Generate my plan**.")
        return
    show_nutrition_result(nutrition, saved["result"], saved["name"])


# ---------------------------------------------------------------------------
# Finance Manager  (finance.py)
# ---------------------------------------------------------------------------

def finance_plan_form(fin, form_key, button_label):
    with st.form(form_key):
        goal = st.text_input("Savings goal (what are you saving for?)", key=f"{form_key}_goal")
        c1, c2, c3 = st.columns(3)
        pocket = c1.number_input("Monthly pocket money (₹)", min_value=0.0, value=0.0, step=100.0, key=f"{form_key}_pocket")
        price = c2.number_input("Goal price (₹)", min_value=0.0, value=0.0, step=100.0, key=f"{form_key}_price")
        months = c3.number_input("Months to reach goal", min_value=1, max_value=120, value=6, step=1, key=f"{form_key}_months")
        submitted = st.form_submit_button(button_label)
    if submitted:
        ok, message = fin.setup_plan(goal, pocket, price, int(months))
        fin_commit()
        flash("finance", ok, message)
        st.rerun()


def finance_budget_rows(fin):
    rows = []
    for need, limit in fin.data["needs"].items():
        spent = fin.get_category_spent(need)
        rows.append(
            {
                "Category": need,
                "Budget": money(limit),
                "Spent": money(spent),
                "Left": money(round(limit - spent, 2)),
            }
        )
    wants_limit = fin.get_wants_limit()
    wants_spent = fin.get_category_spent("Wants")
    rows.append(
        {
            "Category": "Wants",
            "Budget": money(wants_limit),
            "Spent": money(wants_spent),
            "Left": money(round(wants_limit - wants_spent, 2)),
        }
    )
    return rows


def finance_overview_tab(fin):
    st.markdown("**Category budgets**")
    show_table(finance_budget_rows(fin))
    st.markdown("**Expenses this month**")
    if fin.data["expenses"]:
        show_table(
            [
                {"#": i, "Item": e["name"], "Category": e["category"], "Amount": money(e["amount"])}
                for i, e in enumerate(fin.data["expenses"], start=1)
            ]
        )
        st.caption(f"Total spent: {money(fin.total_spent())}")
    else:
        st.info("No expenses logged yet this month.")


def finance_need_tab(fin, summary):
    gen = form_gen("fin_need")
    st.caption(
        f"Spendable this month: {money(summary['spendable'])}  |  "
        f"Left for Wants after needs: {money(fin.get_wants_limit())}.  "
        "Using an existing category name updates its limit."
    )
    with st.form(f"fin_need_form_{gen}"):
        name = st.text_input("Need category (e.g. Food, Transport)", key=f"fin_need_name_{gen}")
        limit = st.number_input("Monthly limit (₹)", min_value=0.0, value=0.0, step=50.0, key=f"fin_need_limit_{gen}")
        submitted = st.form_submit_button("Set need budget")
    if submitted:
        ok, message = fin.set_need_budget(name, limit)
        fin_commit()
        flash("finance", ok, message)
        if ok:
            bump_form("fin_need")
        st.rerun()


def finance_expense_tab(fin):
    gen = form_gen("fin_expense")
    categories = list(fin.data["needs"].keys()) + ["Wants"]
    with st.form(f"fin_expense_form_{gen}"):
        name = st.text_input("What did you spend on?", key=f"fin_exp_name_{gen}")
        category = st.selectbox("Category", categories, key=f"fin_exp_cat_{gen}")
        amount = st.number_input("Amount (₹)", min_value=0.0, value=0.0, step=10.0, key=f"fin_exp_amount_{gen}")
        submitted = st.form_submit_button("Add expense")
    if submitted:
        ok, message = fin.add_expense(name, category, amount)
        fin_commit()
        flash("finance", ok, message)
        if ok:
            bump_form("fin_expense")
        st.rerun()


def finance_month_tab(fin):
    st.write(
        f"You are in month **{fin.data['month']}** of **{fin.data['months']}**. "
        "Moving on carries leftover money forward, clears this month's expenses "
        "and recalculates the deposit."
    )
    if st.button("📅 Advance to next month", key="fin_advance"):
        ok, message = fin.advance_month()
        fin_commit()
        flash("finance", ok, message)
        st.rerun()

    with st.expander("Create a new plan (replaces the current one)"):
        finance_plan_form(fin, "finance_replace_form", "Replace plan")

    with st.expander("Reset all finance data"):
        confirm = st.checkbox("Yes, erase the plan, budgets and expenses", key="fin_reset_confirm")
        if st.button("Reset finance data", key="fin_reset"):
            if confirm:
                fin.reset_data()
                fin_commit()
                flash("finance", True, "Finance data has been reset.")
                st.rerun()
            else:
                st.warning("Tick the confirmation box first.")


def render_finance():
    st.header("💰 Finance Manager")
    fin = require_backend("finance")
    if fin is None:
        return

    show_flash("finance")
    if not fin.data["month"]:
        st.info("Create a savings plan to get started. Your savings deposit is protected every month.")
        finance_plan_form(fin, "finance_setup_form", "Create plan")
        return

    summary = fin.get_finance_summary()
    price = float(fin.data["price"])
    st.subheader(f"🎯 Goal: {fin.data['goal']}")

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Month", f"{summary['month']} of {fin.data['months']}")
    a2.metric("Saved so far", money(summary["saved"]))
    a3.metric("Goal price", money(price))
    a4.metric("This month's deposit", money(fin.data["deposit"]))
    st.progress(min(1.0, summary["saved"] / price) if price > 0 else 0.0)

    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Spendable this month", money(summary["spendable"]))
    b2.metric("Spent", money(summary["spent"]))
    b3.metric("Remaining", money(summary["remaining"]))
    b4.metric("Carried forward", money(fin.data["carry"]))

    tabs = st.tabs(["📊 Budgets & expenses", "🧾 Need budgets", "➕ Log expense", "📅 Month & plan"])
    with tabs[0]:
        finance_overview_tab(fin)
    with tabs[1]:
        finance_need_tab(fin, summary)
    with tabs[2]:
        finance_expense_tab(fin)
    with tabs[3]:
        finance_month_tab(fin)


# ---------------------------------------------------------------------------
# Study Planner  (study.py)
# ---------------------------------------------------------------------------

STATUS_LABELS = {
    "OK": "🟢 OK",
    "TIGHT": "🟡 TIGHT",
    "OVERLOADED": "🔴 OVERLOADED",
    "WATCH": "🟡 WATCH",
    "WEAK": "🔴 WEAK",
}


def task_lines(study, tasks):
    return "\n".join(
        f"- **{t['title']}** ({t['subject']}): {study.left_text(study.days_left(t))}, "
        f"{t['priority']} priority, {t['hours']:g}h"
        for t in tasks
    )


def study_alerts(study, tasks):
    if not tasks:
        st.info("You have no pending tasks.")
        return
    overdue = sorted((t for t in tasks if study.days_left(t) < 0), key=study.days_left)
    soon = [t for t in tasks if 0 <= study.days_left(t) <= 1]
    if overdue:
        st.error(f"🚨 **Overdue tasks ({len(overdue)})**\n\n{task_lines(study, overdue)}")
    else:
        st.success("No overdue tasks.")
    if soon:
        st.warning(f"⏰ **Due today or tomorrow**\n\n{task_lines(study, soon)}")


def study_add_form(study, tasks):
    gen = form_gen("study")
    today = date.today()
    with st.expander("➕ Add a task", expanded=not tasks):
        with st.form(f"study_add_form_{gen}"):
            title = st.text_input("Task title (max 40 characters)", key=f"study_title_{gen}")
            subject = st.text_input("Subject (max 20 characters)", key=f"study_subject_{gen}")
            due = st.date_input(
                "Due date",
                value=today,
                min_value=today,
                max_value=today + timedelta(days=study.MAX_DAYS_AHEAD),
                key=f"study_due_{gen}",
            )
            priority = st.selectbox("Priority", ["high", "medium", "low"], index=1, key=f"study_priority_{gen}")
            hours = st.number_input("Estimated hours", min_value=0.5, max_value=24.0, value=1.0, step=0.5, key=f"study_hours_{gen}")
            submitted = st.form_submit_button("Add task")
    if submitted:
        ok, message, info = study.add_task_record(title, subject, study.date_text(due), priority, hours)
        if ok and info and info["overloaded"]:
            message += " Warning: your workload is now too heavy. See the Workload tab."
        flash("study", ok, message)
        if ok:
            bump_form("study")
        st.rerun()


def study_tasks_tab(study, tasks):
    study_add_form(study, tasks)
    if not tasks:
        st.info("No pending tasks. Add one above.")
        return

    show_table(
        [
            {
                "No.": i,
                "Title": t["title"],
                "Subject": t["subject"],
                "Due": t["due"],
                "Time left": study.left_text(study.days_left(t)),
                "Priority": t["priority"],
                "Hours": f"{t['hours']:g}",
            }
            for i, t in enumerate(tasks, start=1)
        ]
    )
    st.caption(f"{len(tasks)} pending task(s), {sum(t['hours'] for t in tasks):g} hours of work in total.")

    gen = form_gen("study")
    st.markdown("**Update a task**")
    number = st.selectbox(
        "Choose a task",
        list(range(1, len(tasks) + 1)),
        format_func=lambda i: f"{i}. {tasks[i - 1]['title']} ({tasks[i - 1]['subject']}, due {tasks[i - 1]['due']})",
        key=f"study_pick_{gen}",
    )
    c1, c2 = st.columns(2)
    if c1.button("✅ Mark as complete", key=f"study_done_{gen}"):
        ok, message, _ = study.complete_task_record(number)
        flash("study", ok, message)
        bump_form("study")
        st.rerun()
    confirm = c2.checkbox("Yes, delete this task permanently", key=f"study_confirm_{gen}")
    if c2.button("🗑️ Delete task", key=f"study_delete_{gen}"):
        if confirm:
            ok, message, _ = study.delete_task_record(number)
            flash("study", ok, message)
            bump_form("study")
            st.rerun()
        else:
            st.warning("Tick the confirmation box first.")


def study_urgency_tab(study, tasks):
    ranked = study.get_ranked_tasks(tasks)
    if not ranked:
        st.info("No pending tasks. Nothing to rank.")
        return
    show_table(
        [
            {
                "Rank": r["rank"],
                "Title": r["title"],
                "Subject": r["subject"],
                "Time left": r["time_left"],
                "Priority": r["priority"],
                "Hours": f"{r['hours']:g}",
                "Score": r["score"],
            }
            for r in ranked
        ]
    )
    st.success(f"Start with: {ranked[0]['title']} ({ranked[0]['subject']})")


def study_workload_tab(study, tasks):
    summary = study.get_workload_summary(tasks)
    if not summary["rows"]:
        st.info("No pending tasks, so there is no workload to check.")
        return
    st.caption(
        f"Assumes up to {study.DAILY_STUDY_HOURS} study hours a day, until {study.DAY_END_HOUR}:00 today."
    )
    show_table(
        [
            {
                "Deadline": r["deadline"],
                "When": r["when"],
                "Work due by then (h)": r["work_hours"],
                "Time available (h)": r["capacity_hours"],
                "Load": r["load"],
                "Status": STATUS_LABELS.get(r["status"], r["status"]),
            }
            for r in summary["rows"]
        ]
    )
    if not summary["overloaded"]:
        st.success("Your workload fits inside your available study time.")
        return
    bad = summary["first_bad"]
    pick = summary["suggestion"]
    st.error(
        f"Problem: by {bad['deadline']} you must finish {bad['work_hours']:g} hours of work "
        f"but have only {bad['capacity_hours']:g} hours of study time "
        f"(short by {bad['short_hours']:g})."
    )
    st.warning(f"To finish everything on time you would need about {bad['needed_per_day']:g} study hours a day.")
    st.info(
        f"Suggestion: ask for more time on '{pick['title']}' "
        f"({pick['priority']} priority, {pick['hours']:g}h), or reduce its hours."
    )


def study_weak_tab(study, tasks):
    rows = study.get_weak_subjects(tasks)
    if not rows:
        st.info("No data yet. Add some tasks first.")
        return
    st.caption("Subject risk (0 to 100, higher = needs more attention).")
    show_table(
        [
            {
                "Subject": r["name"],
                "Score": r["score"],
                "Status": STATUS_LABELS.get(r["status"], r["status"]),
                "Why": r["why"],
            }
            for r in rows
        ]
    )
    if rows[0]["status"] == "OK":
        st.success("All subjects look on track.")
    else:
        st.warning(f"Focus on {rows[0]['name']} first.")


def study_history_tab(study):
    history = study.load_history()
    if not history:
        st.info("No completed tasks yet.")
        return
    rows = []
    on_time = 0
    for t in reversed(history):
        late = (study.to_date(t["completed_on"]) - study.to_date(t["due"])).days
        if late <= 0:
            on_time += 1
            result = "On time"
        else:
            result = f"{late} {study.day_word(late)} late"
        rows.append(
            {
                "Title": t["title"],
                "Subject": t["subject"],
                "Due": t["due"],
                "Done on": t["completed_on"],
                "Result": result,
            }
        )
    h1, h2, h3 = st.columns(3)
    h1.metric("Completed", len(history))
    h2.metric("On time", on_time)
    h3.metric("On-time rate", f"{round(on_time * 100 / len(history))}%")
    show_table(rows)


def render_study():
    st.header("📚 Study Planner")
    study = require_backend("study")
    if study is None:
        return
    if study_uses_stand_in():
        st.info(
            "`utils.py` was not found next to study.py, so a built-in stand-in is used. "
            "Only the command-line menu needs it; this page is not affected."
        )
    show_flash("study")
    st.caption(study.now_text())

    tasks = study.load_tasks()
    study_alerts(study, tasks)

    tabs = st.tabs(["📋 Tasks", "🔥 Urgency", "⚖️ Workload", "🎯 Weak subjects", "✅ History"])
    with tabs[0]:
        study_tasks_tab(study, tasks)
    with tabs[1]:
        study_urgency_tab(study, tasks)
    with tabs[2]:
        study_workload_tab(study, tasks)
    with tabs[3]:
        study_weak_tab(study, tasks)
    with tabs[4]:
        study_history_tab(study)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

RENDERERS = {
    "Home": render_home,
    "Gym Trainer": render_gym,
    "Nutritionist": render_nutrition,
    "Finance Manager": render_finance,
    "Study Planner": render_study,
}


def main():
    st.set_page_config(page_title="Smart Chhatra", page_icon="🎓", layout="wide")
    st.session_state.setdefault("page", "Home")
    fin_load()
    render_sidebar()
    RENDERERS[st.session_state["page"]]()


if __name__ == "__main__":
    main()