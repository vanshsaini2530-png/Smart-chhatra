"""
Smart Chhatra - Nutrition Module
--------------------------------
Calculates BMI, classifies it (Underweight / Normal / Overweight),
and generates a non-repeating 7-day meal plan with calorie and protein targets.
"""

import os
import re

UNDERWEIGHT_BELOW = 18.5
OVERWEIGHT_FROM = 25.0

MIN_PLAUSIBLE_BMI = 10.0
MAX_PLAUSIBLE_BMI = 70.0
REFER_BELOW_BMI = 16.0
REFER_FROM_BMI = 40.0
MIN_AGE_FOR_PLAN = 18

DISCLAIMER = (
    "General guidance, not medical advice. If you have diabetes, thyroid "
    "issues, are pregnant, or have any allergy or medical condition, please "
    "consult a doctor or registered dietitian before following this plan."
)

TARGETS = {
    "Underweight": {
        "goal": "Weight gain (surplus of +300-500 kcal)",
        "male": ("2800-3000 kcal", "110-130 g"),
        "female": ("2200-2400 kcal", "85-100 g"),
    },
    "Normal": {
        "goal": "Maintenance / fitness",
        "male": ("2300-2500 kcal", "90-110 g"),
        "female": ("1800-2000 kcal", "70-85 g"),
    },
    "Overweight": {
        "goal": "Fat loss (deficit of -400-500 kcal)",
        "male": ("1900-2100 kcal", "100-120 g"),
        "female": ("1500-1700 kcal", "80-95 g"),
    },
}

PORTIONS = {
    "Underweight": {
        "male": {
            "LR": "4 rotis",
            "DR": "3 rotis",
            "P": "3",
            "E": "4",
            "T": "3",
            "C": "3",
            "RICE": "1 cup rice",
            "OM": "",
        },
        "female": {
            "LR": "3 rotis",
            "DR": "2-3 rotis",
            "P": "2",
            "E": "3",
            "T": "2",
            "C": "2",
            "RICE": "3/4 cup rice",
            "OM": "",
        },
    },
    "Normal": {
        "male": {
            "LR": "3 rotis",
            "DR": "2-3 rotis",
            "P": "2",
            "E": "3",
            "T": "2",
            "C": "3",
            "RICE": "1 cup rice",
            "OM": "",
        },
        "female": {
            "LR": "2 rotis",
            "DR": "2 rotis",
            "P": "2",
            "E": "2",
            "T": "1-2",
            "C": "2",
            "RICE": "1/2 cup rice",
            "OM": "",
        },
    },
    "Overweight": {
        "male": {
            "LR": "2 rotis",
            "DR": "1-2 rotis",
            "P": "2",
            "E": "3",
            "T": "1-2",
            "C": "3",
            "RICE": "1/2 cup rice",
            "OM": "3-egg-white omelette + 1 whole egg",
        },
        "female": {
            "LR": "1-2 rotis",
            "DR": "1 roti",
            "P": "1",
            "E": "2",
            "T": "1",
            "C": "2",
            "RICE": "1/2 cup rice",
            "OM": "2 eggs (1 whole + whites)",
        },
    },
}

MEALS = {
    "Underweight": {
        "veg": {
            "Breakfast": [
                "{P} paneer parathas, curd, banana shake",
                "{P} aloo parathas with butter, curd, handful of nuts",
                "Paneer-cheese sandwich, glass of milk, banana",
                "Veg poha with peanuts, curd, banana shake",
                "Besan chilla stuffed with paneer, milk, fruit",
                "Peanut-butter banana oats with milk and nuts",
                "{P} methi theplas with curd, glass of milk",
            ],
            "Mid-morning": [
                "Peanut butter sandwich, glass of milk",
                "Banana-dates smoothie, handful of nuts",
                "Cheese sandwich, glass of milk",
                "Mixed dry fruits, lassi",
                "Banana with peanut butter, glass of milk",
                "2 dry-fruit ladoos, glass of milk",
                "Fruit custard, handful of nuts",
            ],
            "Lunch": [
                "{LR}, rajma/chole, rice, dal, salad",
                "{LR}, paneer curry, rice, dal, salad",
                "{LR}, kadhi, rice, mixed veg sabzi, curd",
                "{LR}, soya chunk curry, rice, dal, salad",
                "Veg pulao with paneer, raita, dal, salad",
                "{LR}, dal makhani, rice, salad",
                "{LR}, matar paneer, rice, curd",
            ],
            "Evening": [
                "Soya chunks or sprouts chaat, dry fruits, lassi",
                "Peanut chaat, banana, milk",
                "Paneer tikka (4-5 pieces), lassi",
                "Roasted chana, dry fruits, milkshake",
                "Sweet potato chaat, glass of milk",
                "Peanut-jaggery chikki (2 pieces), banana",
                "Hummus-veg wrap, lassi",
            ],
            "Dinner": [
                "{DR}, paneer bhurji, dal, curd",
                "{DR}, chole, mixed veg, curd",
                "{DR}, soya curry, dal, salad",
                "{DR}, palak paneer, dal, curd",
                "Vegetable khichdi with ghee, curd, papad",
                "{DR}, dal tadka, paneer sabzi, curd",
                "{DR}, mixed veg, rajma, salad",
            ],
            "Before bed": [
                "Milk with dates/almonds",
                "Warm milk with 4-5 almonds",
                "Banana with a glass of milk",
                "Milk with dates and walnuts",
                "Almond milkshake",
                "Warm turmeric milk with almonds",
                "Milk with soaked figs (anjeer)",
            ],
        },
        "nonveg": {
            "Breakfast": [
                "{E}-egg omelette, {T} toast, milk, banana",
                "{E} boiled eggs, {T} toast with butter, banana shake",
                "{P} egg parathas, curd, fruit",
                "Chicken sandwich, milk, banana",
                "Egg bhurji, {T} toast, milk, handful of nuts",
                "Egg-cheese sandwich with {T} toast, milk, banana",
                "{P} keema parathas, curd, fruit",
            ],
            "Mid-morning": [
                "2 boiled eggs, handful of nuts",
                "2 boiled eggs, banana",
                "Peanut butter toast, milk",
                "Chicken salad wrap (small), fruit",
                "2 boiled eggs, peanut butter toast",
                "Small egg sandwich, banana",
                "Tuna sandwich, glass of milk",
            ],
            "Lunch": [
                "{LR}, chicken curry, rice, dal",
                "{LR}, fish curry, rice, dal, salad",
                "{LR}, egg curry, rice, sabzi",
                "Chicken biryani (moderate), raita, salad",
                "{LR}, chicken keema, dal, curd",
                "{LR}, egg bhurji, rice, dal, salad",
                "Chicken fried rice (moderate), raita, salad",
            ],
            "Evening": [
                "Chicken sandwich, lassi",
                "Egg sandwich, milk",
                "2 boiled eggs, dry fruits, lassi",
                "Chicken tikka (4-5 pieces), milkshake",
                "1 egg roll, lassi",
                "Chicken soup, toast, banana",
                "2 boiled eggs, peanut chaat",
            ],
            "Dinner": [
                "{DR}, egg curry or fish, dal, curd",
                "{DR}, chicken curry, dal, salad",
                "{DR}, fish fry, dal, curd",
                "Egg fried rice with veggies, curd",
                "{DR}, chicken keema, dal, salad",
                "{DR}, butter chicken (light), dal, salad",
                "{DR}, egg bhurji, dal, curd",
            ],
            "Before bed": [
                "Milk with almonds",
                "Warm milk with 4-5 almonds",
                "Banana with a glass of milk",
                "Milk with dates and walnuts",
                "Almond milkshake",
                "Warm turmeric milk with almonds",
                "Milk with soaked figs (anjeer)",
            ],
        },
    },
    "Normal": {
        "veg": {
            "Breakfast": [
                "Veg poha/upma, curd, fruit",
                "Moong dal chilla x{C}, curd",
                "Stuffed paneer/veg sandwich, fruit",
                "Idli (3-4) with sambar and chutney",
                "Oats with milk, fruits and nuts",
                "Vegetable upma, glass of milk, fruit",
                "Dosa with sambar and chutney",
            ],
            "Mid-morning": [
                "Buttermilk, handful of nuts",
                "Fruit, buttermilk",
                "Fruit, 5-6 almonds",
                "Coconut water, fruit",
                "Handful of roasted nuts, green tea",
                "Small glass of lassi, fruit",
                "Orange/guava, handful of peanuts",
            ],
            "Lunch": [
                "{LR}, dal, sabzi, {RICE}, salad",
                "{LR}, rajma, salad, curd",
                "{LR}, paneer sabzi, dal, salad",
                "Veg pulao, raita, dal, salad",
                "{LR}, chole, salad, curd",
                "{LR}, kadhi, sabzi, salad",
                "{LR}, soya chunk curry, salad, curd",
            ],
            "Evening": [
                "Roasted chana, green tea",
                "Roasted makhana, green tea",
                "Sprouts chaat, green tea",
                "Fruit bowl, green tea",
                "Corn chaat, green tea",
                "Roasted peanuts, green tea",
                "Grilled paneer cubes, green tea",
            ],
            "Dinner": [
                "{DR}, paneer/soya curry, veg",
                "{DR}, dal, sabzi, salad",
                "{DR}, mixed veg curry, curd",
                "Vegetable khichdi, curd, salad",
                "{DR}, tofu/paneer bhurji, veg",
                "{DR}, palak paneer, salad",
                "{DR}, matar sabzi, dal, curd",
            ],
        },
        "nonveg": {
            "Breakfast": [
                "{E}-egg bhurji, {T} toast, fruit",
                "{E}-egg omelette, {T} toast, fruit",
                "Egg sandwich, fruit, milk",
                "Veg poha with 2 boiled eggs",
                "Moong chilla x{C}, 1 boiled egg, curd",
                "{E} boiled eggs, {T} toast, fruit",
                "Chicken sandwich, fruit, milk",
            ],
            "Mid-morning": [
                "Fruit, handful of nuts",
                "Fruit, 5-6 almonds",
                "Buttermilk, fruit",
                "Handful of nuts, green tea",
                "Coconut water, fruit",
                "Fruit, 1 boiled egg",
                "Small glass of lassi, fruit",
            ],
            "Lunch": [
                "{LR}, chicken/fish curry, dal, salad",
                "{LR}, egg curry, sabzi, salad",
                "{LR}, grilled chicken, dal, salad",
                "{LR}, fish curry, {RICE}, salad",
                "Chicken pulao, raita, salad",
                "{LR}, egg bhurji, dal, salad",
                "{LR}, fish fry, dal, salad",
            ],
            "Evening": [
                "2 boiled eggs, green tea",
                "1 boiled egg, green tea",
                "Chicken soup, green tea",
                "Roasted chana, green tea",
                "Chicken tikka (3-4 pieces), green tea",
                "Egg salad, green tea",
                "Sprouts chaat, green tea",
            ],
            "Dinner": [
                "{DR}, grilled chicken or egg curry, veg",
                "{DR}, fish curry, veg",
                "{DR}, egg bhurji, dal, salad",
                "{DR}, chicken stir-fry with veggies",
                "Egg fried rice (small portion), veg soup",
                "{DR}, fish fry, veg, salad",
                "{DR}, chicken curry, veg",
            ],
        },
    },
    "Overweight": {
        "veg": {
            "Breakfast": [
                "Besan/moong chilla x{C}, mint chutney",
                "Vegetable oats, 1 fruit",
                "Vegetable daliya, curd",
                "Low-oil paneer bhurji, {T} toast",
                "Idli (2-3) with sambar",
                "Small bowl vegetable upma, curd",
                "Sprouts poha, curd",
            ],
            "Mid-morning": [
                "Fruit, green tea",
                "Apple/guava, green tea",
                "Cucumber-carrot sticks, green tea",
                "Papaya/orange, green tea",
                "Buttermilk, 5 almonds",
                "Roasted chana, green tea",
                "Fruit chaat (no sugar), green tea",
            ],
            "Lunch": [
                "{LR}, dal, sabzi, large salad, curd",
                "{LR}, rajma (small bowl), large salad",
                "{LR}, paneer/tofu sabzi, large salad",
                "Vegetable daliya khichdi, large salad, curd",
                "{LR}, mixed veg, dal, cucumber raita",
                "{LR}, palak dal, sabzi, large salad",
                "{LR}, soya chunk sabzi, large salad, curd",
            ],
            "Evening": [
                "Sprouts salad or soya chunks",
                "Roasted chana, green tea",
                "Sprouts salad, green tea",
                "Roasted makhana, green tea",
                "Boiled chana chaat, green tea",
                "Clear vegetable soup, roasted makhana",
                "Grilled paneer cubes (small portion), green tea",
            ],
            "Dinner": [
                "{DR}, paneer/tofu sabzi, veg soup",
                "{DR}, dal, sauteed veg, salad",
                "Vegetable soup, {DR}, paneer/dal",
                "{DR}, mixed veg curry, salad",
                "Moong dal khichdi (small bowl), salad",
                "{DR}, lauki/tori sabzi, dal, salad",
                "Grilled paneer/tofu with sauteed veg, {DR}",
            ],
        },
        "nonveg": {
            "Breakfast": [
                "{OM}, {T} toast",
                "2 boiled eggs, fruit, green tea",
                "Moong chilla x{C}, 1 boiled egg",
                "Vegetable oats, 1 boiled egg",
                "Egg-white bhurji with veggies, {T} toast",
                "Egg-white veggie sandwich ({T} toast), green tea",
                "Vegetable daliya, 1 boiled egg",
            ],
            "Mid-morning": [
                "Fruit, green tea",
                "Apple/guava, green tea",
                "Cucumber-carrot sticks, green tea",
                "Papaya/orange, green tea",
                "Buttermilk, 5 almonds",
                "Roasted chana, green tea",
                "Fruit chaat (no sugar), green tea",
            ],
            "Lunch": [
                "{LR}, grilled chicken/fish, large salad",
                "{LR}, light egg curry, large salad",
                "{LR}, grilled chicken tikka, dal, large salad",
                "Grilled fish, sauteed veg, {LR}",
                "Chicken soup, large salad, {LR}",
                "{LR}, egg-white bhurji, dal, large salad",
                "{LR}, light fish curry, large salad",
            ],
            "Evening": [
                "2 boiled eggs or chicken soup",
                "1 boiled egg or clear soup",
                "Roasted chana, green tea",
                "Sprouts salad, green tea",
                "3 boiled egg whites, green tea",
                "Grilled chicken pieces (3-4), green tea",
                "Clear chicken soup, green tea",
            ],
            "Dinner": [
                "{DR}, chicken/egg + sauteed veg",
                "Grilled fish/chicken, sauteed veg, {DR}",
                "{DR}, egg-white bhurji, veg soup",
                "Clear chicken soup, sauteed veg, {DR}",
                "{DR}, grilled chicken, salad",
                "{DR}, light fish curry, sauteed veg",
                "Egg-white omelette, sauteed veg, {DR}",
            ],
        },
    },
}

DAYS = ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"]


def validate_data():
    for cat, diets in MEALS.items():
        for diet, slots in diets.items():
            for slot, options in slots.items():
                if len(options) < len(DAYS):
                    raise ValueError(
                        f"{cat}/{diet}/{slot} has only {len(options)} options; "
                        f"need at least {len(DAYS)}."
                    )
                if len(set(options)) != len(options):
                    raise ValueError(f"{cat}/{diet}/{slot} contains duplicate options.")
                for gender in ("male", "female"):
                    for opt in options:
                        opt.format(**PORTIONS[cat][gender])


def normalize_gender(gender):
    value = str(gender).strip().lower()
    mapping = {
        "m": "male",
        "male": "male",
        "f": "female",
        "female": "female",
    }
    return mapping.get(value)


def normalize_diet(diet):
    value = str(diet).strip().lower()
    mapping = {
        "v": "veg",
        "veg": "veg",
        "vegetarian": "veg",
        "n": "nonveg",
        "nonveg": "nonveg",
        "non-veg": "nonveg",
        "non veg": "nonveg",
        "non-vegetarian": "nonveg",
    }
    return mapping.get(value)


def normalize_height_cm(height_value):
    val = float(height_value)
    if 1.0 <= val <= 2.5:
        val = val * 100.0
    return round(val, 1)


def calculate_bmi(weight_kg, height_cm):
    height_m = float(height_cm) / 100.0
    return round(float(weight_kg) / (height_m ** 2), 1)


def classify_bmi(bmi):
    if bmi < UNDERWEIGHT_BELOW:
        return "Underweight"
    if bmi < OVERWEIGHT_FROM:
        return "Normal"
    return "Overweight"


def build_week_plan(category, gender, diet):
    portions = PORTIONS[category][gender]
    slots = MEALS[category][diet]
    plan = {}
    for i, day in enumerate(DAYS):
        plan[day] = {}
        for slot, options in slots.items():
            plan[day][slot] = options[i % len(options)].format(**portions)
    return plan


def render_report(name, age, gender, diet, height, weight, bmi, category, plan):
    line = "=" * 72
    kcal, protein = TARGETS[category][gender]
    out = [
        line,
        "SMART CHHATRA - PERSONAL NUTRITION PLAN",
        line,
        f"Name        : {name}",
        f"Age         : {age}",
        f"Gender      : {gender.capitalize()}",
        f"Diet type   : {'Vegetarian' if diet == 'veg' else 'Non-Vegetarian'}",
        f"Height      : {height:g} cm",
        f"Weight      : {weight:g} kg",
        f"BMI         : {bmi:.1f}  ->  {category.upper()}",
        f"Goal        : {TARGETS[category]['goal']}",
        f"Daily target: {kcal}  |  protein {protein}",
        line,
    ]

    for day, meals in plan.items():
        out.append(f"\n{day}")
        out.append("-" * 72)
        for slot, text in meals.items():
            out.append(f"  {slot:<12}: {text}")

    out += [
        "",
        line,
        "Tips: drink 2.5-3.5 L water daily; re-check your BMI every 4 weeks, "
        "as your plan changes with your category.",
        DISCLAIMER,
        line,
    ]
    return "\n".join(out)


def get_nutrition_plan(name, age, height_value, weight_kg, gender, diet):
    """Clean entry point for Streamlit or other modules."""
    validate_data()
    clean_name = str(name).strip() or "Student"
    clean_age = int(age)
    norm_gender = normalize_gender(gender)
    norm_diet = normalize_diet(diet)

    if clean_age < MIN_AGE_FOR_PLAN:
        return {
            "status": "referral",
            "reason": (
                f"Hi {clean_name}! This automatic plan is for adults ({MIN_AGE_FOR_PLAN}+). "
                "For growing children and teenagers, BMI is judged against age-based "
                "growth charts, which this tool does not use."
            ),
            "report": None,
            "plan": None,
        }

    if norm_gender is None or norm_diet is None:
        return {
            "status": "error",
            "reason": "Please choose a valid gender (Male/Female) and diet type (Veg/Non-Veg).",
            "report": None,
            "plan": None,
        }

    height_cm = normalize_height_cm(height_value)
    weight_val = float(weight_kg)
    bmi = calculate_bmi(weight_val, height_cm)

    if not (MIN_PLAUSIBLE_BMI <= bmi <= MAX_PLAUSIBLE_BMI):
        return {
            "status": "error",
            "reason": f"BMI of {bmi:.1f} looks unrealistic - please re-check height and weight.",
            "report": None,
            "plan": None,
        }

    category = classify_bmi(bmi)

    if bmi < REFER_BELOW_BMI:
        return {
            "status": "referral",
            "reason": (
                f"Your BMI is {bmi:.1f} (severely underweight). "
                "Please consult a doctor or registered dietitian for a personal plan."
            ),
            "report": None,
            "plan": None,
        }

    if bmi >= REFER_FROM_BMI:
        return {
            "status": "referral",
            "reason": (
                f"Your BMI is {bmi:.1f} (severe obesity range). "
                "Please consult a doctor or registered dietitian for a personal plan."
            ),
            "report": None,
            "plan": None,
        }

    plan = build_week_plan(category, norm_gender, norm_diet)
    report = render_report(
        clean_name,
        clean_age,
        norm_gender,
        norm_diet,
        height_cm,
        weight_val,
        bmi,
        category,
        plan,
    )
    kcal, protein = TARGETS[category][norm_gender]

    return {
        "status": "ok",
        "bmi": bmi,
        "category": category,
        "goal": TARGETS[category]["goal"],
        "calories": kcal,
        "protein": protein,
        "plan": plan,
        "report": report,
    }


def safe_filename(name, output_dir=None):
    base = re.sub(r"[^\w-]+", "", str(name).strip().replace(" ", "_"))[:40] or "user"
    target_dir = output_dir if output_dir else os.getcwd()
    os.makedirs(target_dir, exist_ok=True)
    filename = f"{base}_diet_plan.txt"
    full_path = os.path.join(target_dir, filename)
    n = 2
    while os.path.exists(full_path):
        filename = f"{base}_diet_plan_{n}.txt"
        full_path = os.path.join(target_dir, filename)
        n += 1
    return full_path


def ask_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("  Please enter a value.")


def ask_number(prompt, lo, hi, as_int=False):
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw) if as_int else float(raw)
        except ValueError:
            print("  Please enter a valid number.")
            continue
        if lo <= value <= hi:
            return value
        print(f"  Value must be between {lo} and {hi}.")


def ask_height_cm():
    while True:
        raw = input("Height (cm, or metres like 1.72): ").strip()
        try:
            value = float(raw)
        except ValueError:
            print("  Please enter a valid number.")
            continue
        if 1.0 <= value <= 2.5:
            value *= 100
        if 100 <= value <= 250:
            return round(value, 1)
        print("  Height must be between 100 and 250 cm (1.0 - 2.5 m).")


def ask_choice(prompt, mapping):
    while True:
        raw = input(prompt).strip().lower()
        if raw in mapping:
            return mapping[raw]
        print(f"  Please choose one of: {', '.join(sorted(set(mapping)))}")


def print_referral(reason):
    print("\n" + "=" * 72)
    print(reason)
    print("Please consult a doctor or registered dietitian for a personal plan.")
    print("=" * 72)


def main():
    validate_data()

    print("=" * 72)
    print("  Welcome to SMART CHHATRA - your personal nutritionist")
    print("=" * 72)

    name = ask_text("Name: ")
    age = ask_number("Age (years): ", 5, 100, as_int=True)

    if age < MIN_AGE_FOR_PLAN:
        print_referral(
            f"Hi {name}! This automatic plan is for adults ({MIN_AGE_FOR_PLAN}+). "
            "For growing children and teenagers, BMI is judged against age-based "
            "growth charts, which this tool does not use."
        )
        return

    while True:
        height = ask_height_cm()
        weight = ask_number("Weight (kg): ", 25, 300)
        bmi = calculate_bmi(weight, height)
        if MIN_PLAUSIBLE_BMI <= bmi <= MAX_PLAUSIBLE_BMI:
            break
        print(f"  BMI of {bmi} looks unrealistic - please re-check height and weight.")

    gender = ask_choice(
        "Gender (m/f): ",
        {"m": "male", "male": "male", "f": "female", "female": "female"},
    )
    diet = ask_choice(
        "Meal type - veg or non-veg (v/n): ",
        {
            "v": "veg",
            "veg": "veg",
            "n": "nonveg",
            "nonveg": "nonveg",
            "non-veg": "nonveg",
        },
    )

    result = get_nutrition_plan(name, age, height, weight, gender, diet)
    if result["status"] == "referral":
        print_referral(result["reason"])
        return
    if result["status"] == "error":
        print("\n" + result["reason"])
        return

    print("\n" + result["report"])

    save = input("\nSave this plan to a text file? (y/n): ").strip().lower()
    if save in ("y", "yes"):
        full_path = safe_filename(name)
        try:
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(result["report"])
            print(f"Saved as {full_path}")
        except OSError as err:
            print(f"Could not save the file: {err}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\nCancelled. Take care!")