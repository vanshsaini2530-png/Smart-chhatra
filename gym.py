import datetime


CARDIO_PLANS = {
    "1": "20-25 minutes low-impact cardio",
    "2": "10-15 minutes light cardio",
    "3": "15-20 minutes moderate cardio",
}


MALE_WORKOUTS = {
    "Monday": [
        "CHEST (Heavy + Pump)",
        "Barbell Bench Press - 5x5",
        "Incline Dumbbell Press - 4x8-10",
        "Flat Dumbbell Press - 3x10-12",
        "Cable Fly - 4x12-15",
        "Weighted Dips - 3xAMRAP",
        "Push-ups (Drop Set) - 2xFailure",
    ],
    "Tuesday": [
        "BACK (Thickness + Width)",
        "Deadlift - 5x5",
        "Weighted Pull-ups - 4x8",
        "Barbell Row - 4x8-10",
        "Lat Pulldown - 3x12",
        "Seated Cable Row - 3x12",
        "Face Pull - 3x15",
    ],
    "Wednesday": [
        "LEGS (Mass Builder)",
        "Back Squat - 5x5",
        "Leg Press - 4x10",
        "Romanian Deadlift - 4x8",
        "Walking Lunges - 3x20 steps",
        "Leg Curl - 3x12",
        "Standing Calf Raise - 5x15",
    ],
    "Thursday": [
        "SHOULDERS (3D Delts)",
        "Overhead Press - 5x5",
        "Dumbbell Lateral Raise - 5x12-15",
        "Cable Lateral Raise - 3x15",
        "Rear Delt Fly - 4x15",
        "Upright Row - 3x10",
        "Shrugs - 4x12",
    ],
    "Friday": [
        "ARMS (Biceps + Triceps)",
        "BICEPS:",
        "Barbell Curl - 5x8",
        "Incline Dumbbell Curl - 4x10",
        "Hammer Curl - 3x12",
        "Preacher Curl - 3x12",
        "TRICEPS:",
        "Close-Grip Bench Press - 5x6",
        "Skull Crushers - 4x8",
        "Rope Pushdown - 3x12",
        "Overhead Cable Extension - 3x12",
    ],
    "Saturday": [
        "WEAK POINTS + ABS",
        "Choose 2 lagging muscles - 4 exercises each",
        "Hanging Leg Raises - 4x15",
        "Cable Crunch - 4x20",
        "Weighted Plank - 3x1 minute",
    ],
    "Sunday": [
        "REST DAY",
        "Light walking or mobility",
    ],
}


FEMALE_WORKOUTS = {
    "Monday": [
        "CHEST WORKOUT",
        "Bench Press - 3x10",
        "Incline Dumbbell Press - 3x10",
        "Flat Dumbbell Press - 2x12",
        "Cable Fly - 2x12",
        "Push-ups - 2x8",
    ],
    "Tuesday": [
        "BACK WORKOUT",
        "Lat Pulldown - 3x10",
        "Seated Cable Row - 3x10",
        "Dumbbell Row - 2x12",
        "Face Pull - 2x12",
    ],
    "Wednesday": [
        "LEG WORKOUT",
        "Bodyweight Squats - 3x12",
        "Leg Press - 3x10",
        "Romanian Deadlift - 2x10",
        "Walking Lunges - 2x10 steps",
        "Leg Curl - 2x12",
        "Calf Raise - 3x12",
    ],
    "Thursday": [
        "SHOULDER WORKOUT",
        "Dumbbell Shoulder Press - 3x10",
        "Lateral Raise - 2x12",
        "Rear Delt Fly - 2x12",
        "Shrugs - 2x12",
    ],
    "Friday": [
        "ARMS WORKOUT",
        "BICEPS:",
        "Dumbbell Curl - 2x12",
        "Hammer Curl - 2x12",
        "TRICEPS:",
        "Rope Pushdown - 2x12",
        "Overhead Extension - 2x12",
    ],
    "Saturday": [
        "FULL BODY + ABS",
        "Bodyweight Squats - 2x12",
        "Dumbbell Row - 2x12",
        "Dumbbell Press - 2x10",
        "Hanging Knee Raises - 2x10",
        "Cable Crunch - 2x12",
        "Plank - 2x20 seconds",
    ],
    "Sunday": [
        "REST DAY",
        "Light walking or mobility",
    ],
}


def get_cardio_plan(body_choice):
    code = str(body_choice).strip()
    return CARDIO_PLANS.get(code, "15 minutes light cardio")


def get_workouts_by_gender(gender_choice):
    code = str(gender_choice).strip()
    if code == "1":
        return "Male", MALE_WORKOUTS
    if code == "2":
        return "Female", FEMALE_WORKOUTS
    return None, None


def get_training_tips(gender_choice, body_choice):
    g_code = str(gender_choice).strip()
    b_code = str(body_choice).strip()

    tips = [
        "Follow proper exercise form",
        "Take proper rest between sets",
        "Stay hydrated",
        "Take proper sleep",
        "Focus on consistency",
    ]

    if b_code == "1":
        tips.insert(1, "Prioritize controlled reps and steady pacing over heavy ego lifting")
        tips.append("Pair steady cardio with a sustainable calorie deficit")
    elif b_code == "2":
        tips.insert(1, "Increase weight gradually and track progressive overload")
        tips.append("Support recovery with adequate calories and protein")
    else:
        tips.insert(1, "Increase weight gradually while maintaining clean form")
        tips.append("Balance strength progression with steady conditioning")

    if g_code == "2":
        tips.append("Build confidence with compound lifts before adding heavy isolation load")

    return tips


def get_gym_session(gender_choice, body_choice, target_day=None):
    now = datetime.datetime.now()
    day_name = target_day if target_day else now.strftime("%A")
    gender_label, workouts = get_workouts_by_gender(gender_choice)

    if workouts is None:
        return {
            "error": "Invalid gender choice! Please select 1 (Male) or 2 (Female).",
            "date": now.strftime("%d-%m-%Y"),
            "time": now.strftime("%I:%M %p"),
            "day": day_name,
        }

    cardio = get_cardio_plan(body_choice)
    tips = get_training_tips(gender_choice, body_choice)

    return {
        "error": None,
        "date": now.strftime("%d-%m-%Y"),
        "time": now.strftime("%I:%M %p"),
        "day": day_name,
        "gender": gender_label,
        "cardio": cardio,
        "today_exercises": workouts.get(day_name, []),
        "weekly_plan": workouts,
        "tips": tips,
    }


def _run_cli():
    print("=" * 64)
    print("  Welcome to SMART CHHATRA - your personal gym trainer")
    print("=" * 64)

    now = datetime.datetime.now()
    today = now.strftime("%A")
    current_date = now.strftime("%d-%m-%Y")
    current_time = now.strftime("%I:%M %p")

    print("\nDate:", current_date)
    print("Time:", current_time)
    print("Today:", today)

    print("\nSELECT YOUR GENDER")
    print("1. Male")
    print("2. Female")
    gender = input("Enter your choice (1/2): ").strip()

    print("\nSELECT YOUR BODY TYPE")
    print("1. Overweight")
    print("2. Underweight")
    print("3. Normal Weight")
    body = input("Enter your choice (1/2/3): ").strip()

    session = get_gym_session(gender, body, target_day=today)
    if session["error"]:
        print("\n" + session["error"])
        return

    workouts = session["weekly_plan"]
    cardio = session["cardio"]
    tips = session["tips"]

    print("\n===================================")
    print("             WORKOUT MENU")
    print("===================================")
    print("1. Today's Workout")
    print("2. Complete Weekly Plan")
    choice = input("\nEnter your choice (1/2): ").strip()

    if choice == "1":
        print("\n===================================")
        print("           TODAY'S WORKOUT")
        print("===================================")
        print("Date:", current_date)
        print("Time:", current_time)
        print("Day:", today)
        print("\nYOUR EXERCISES:")
        for exercise in workouts[today]:
            print("-", exercise)

        if today != "Sunday":
            print("\nCARDIO:")
            print(cardio)
        else:
            print("\nEnjoy your rest day!")

    elif choice == "2":
        print("\n===================================")
        print("        COMPLETE WEEKLY PLAN")
        print("===================================")
        for day, exercises in workouts.items():
            print("\n-------------------------------")
            print(day.upper())
            print("-------------------------------")
            for exercise in exercises:
                print("-", exercise)
            if day != "Sunday":
                print("CARDIO:", cardio)
        print("\nYour complete weekly plan is ready!")

    else:
        print("\nInvalid choice! Please select 1 or 2.")

    print("\n===================================")
    print("            TRAINING TIPS")
    print("===================================")
    for tip in tips:
        print("-", tip)

    print("\n===================================")
    print("   THANK YOU FOR USING SMART CHHATRA GYM TRAINER")
    print("===================================")


if __name__ == "__main__":
    _run_cli()