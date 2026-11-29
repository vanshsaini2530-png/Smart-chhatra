"""
Smart Chhatra - Finance Module (Pure Python)
------------------------------------------
Manages monthly pocket money, savings goal deposits, need category budgets,
expense tracking, and month-to-month carry-forward balance.
"""

data = {
    "pocket": 0.0,
    "goal": "",
    "price": 0.0,
    "months": 0,
    "month": 0,
    "saved": 0.0,
    "carry": 0.0,
    "deposit": 0.0,
    "needs": {},
    "expenses": [],
}


def reset_data():
    data.clear()
    data.update(
        {
            "pocket": 0.0,
            "goal": "",
            "price": 0.0,
            "months": 0,
            "month": 0,
            "saved": 0.0,
            "carry": 0.0,
            "deposit": 0.0,
            "needs": {},
            "expenses": [],
        }
    )


def total_spent():
    return round(sum(float(item["amount"]) for item in data["expenses"]), 2)


def get_wants_limit():
    summary = get_finance_summary()
    return round(summary["spendable"] - sum(data["needs"].values()), 2)


def get_category_spent(category):
    return round(
        sum(float(item["amount"]) for item in data["expenses"] if item["category"] == category),
        2,
    )


def get_finance_summary():
    spendable = round(float(data["pocket"]) + float(data["carry"]) - float(data["deposit"]), 2)
    spent = total_spent()
    remaining = round(spendable - spent, 2)
    return {
        "saved": round(float(data["saved"]), 2),
        "spent": spent,
        "remaining": remaining,
        "spendable": spendable,
        "month": int(data["month"]),
    }


def next_month():
    if data["months"] <= 0 or data["month"] >= data["months"]:
        return False

    if data["month"]:
        data["carry"] = get_finance_summary()["remaining"]

    data["month"] += 1
    data["expenses"] = []

    left = round(float(data["price"]) - float(data["saved"]), 2)
    months_left = int(data["months"]) - int(data["month"]) + 1
    if months_left <= 0:
        months_left = 1

    data["deposit"] = round(max(0.0, left) / months_left, 2)
    data["saved"] = round(float(data["saved"]) + data["deposit"], 2)
    return True


def setup_plan(goal, pocket, price, months):
    try:
        clean_goal = str(goal).strip()
        pocket_val = float(pocket)
        price_val = float(price)
        months_val = int(months)
    except (TypeError, ValueError):
        return False, "Please enter numbers correctly."

    if not clean_goal or pocket_val <= 0 or price_val <= 0 or not (1 <= months_val <= 120):
        return False, "Enter a valid goal, pocket money, price and months."

    if round(price_val / months_val, 2) > round(pocket_val, 2):
        return False, "Monthly pocket money is too small for this goal."

    data.update(
        {
            "pocket": round(pocket_val, 2),
            "goal": clean_goal,
            "price": round(price_val, 2),
            "months": months_val,
            "month": 0,
            "saved": 0.0,
            "carry": 0.0,
            "deposit": 0.0,
            "needs": {},
            "expenses": [],
        }
    )
    next_month()
    return True, "Your saving plan is ready!"


def set_need_budget(need_name, limit):
    if not data["month"]:
        return False, "Please create a plan first."

    try:
        clean_name = str(need_name).strip()
        limit_val = round(float(limit), 2)
    except (TypeError, ValueError):
        return False, "Please enter numbers correctly."

    old_limit = float(data["needs"].get(clean_name, 0.0))
    budget = round(sum(data["needs"].values()) - old_limit + limit_val, 2)
    used = get_category_spent(clean_name)
    wants_spent = get_category_spent("Wants")
    spendable = get_finance_summary()["spendable"]

    if (
        not clean_name
        or clean_name == "Wants"
        or limit_val < used
        or limit_val <= 0
        or budget + wants_spent > spendable
    ):
        return False, "Enter a valid need within your spending budget."

    data["needs"][clean_name] = limit_val
    return True, "Need budget added."


def add_expense(name, category, amount):
    if not data["month"]:
        return False, "Please create a plan first."

    try:
        clean_name = str(name).strip()
        clean_category = str(category).strip()
        amount_val = round(float(amount), 2)
    except (TypeError, ValueError):
        return False, "Please enter numbers correctly."

    allowed_categories = list(data["needs"].keys()) + ["Wants"]
    if not clean_name or amount_val <= 0 or clean_category not in allowed_categories:
        return False, "Enter a valid expense and category."

    spent_category = get_category_spent(clean_category)
    limit = get_wants_limit() if clean_category == "Wants" else float(data["needs"].get(clean_category, 0.0))
    remaining = get_finance_summary()["remaining"]

    if amount_val > remaining or round(spent_category + amount_val, 2) > round(limit, 2):
        return False, "Not enough money in this category. Savings are protected."

    data["expenses"].append(
        {
            "name": clean_name,
            "category": clean_category,
            "amount": amount_val,
        }
    )
    return True, "Expense added."


def advance_month():
    if not data["month"]:
        return False, "Please create a plan first."
    if data["month"] >= data["months"]:
        return False, "Goal period finished."
    next_month()
    return True, "New month started; leftover money carried forward."