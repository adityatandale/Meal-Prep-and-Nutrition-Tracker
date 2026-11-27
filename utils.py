"""
Utility functions for the Meal Prep & Nutrition Tracker.
Keeps all data logic (loading, saving, calculations) separate from the UI code in app.py.
"""

import pandas as pd
import os
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

FOODS_PATH = os.path.join(DATA_DIR, "foods.csv")
RECIPES_PATH = os.path.join(DATA_DIR, "recipes.csv")
LOGS_PATH = os.path.join(DATA_DIR, "logs.csv")
PROFILE_PATH = os.path.join(DATA_DIR, "profile.csv")

LOG_COLUMNS = ["date", "meal_type", "food_name", "quantity_servings",
               "calories", "protein_g", "carbs_g", "fat_g"]


# ---------- Loading reference data ----------

def load_foods():
    return pd.read_csv(FOODS_PATH)


def load_recipes():
    df = pd.read_csv(RECIPES_PATH)
    df["ingredients_list"] = df["ingredients"].apply(
        lambda x: [i.strip() for i in x.split(",")]
    )
    return df


# ---------- Logs (meal history) ----------

def load_logs():
    if os.path.exists(LOGS_PATH):
        df = pd.read_csv(LOGS_PATH)
        if not df.empty:
            df["date"] = pd.to_datetime(df["date"]).dt.date
        return df
    return pd.DataFrame(columns=LOG_COLUMNS)


def save_log_entry(entry_date, meal_type, food_name, quantity, food_row):
    """Append one logged food item to logs.csv. quantity is in 'servings' (multiplier of serving_size_g)."""
    logs = load_logs()
    new_row = {
        "date": entry_date,
        "meal_type": meal_type,
        "food_name": food_name,
        "quantity_servings": quantity,
        "calories": round(food_row["calories"] * quantity, 1),
        "protein_g": round(food_row["protein_g"] * quantity, 1),
        "carbs_g": round(food_row["carbs_g"] * quantity, 1),
        "fat_g": round(food_row["fat_g"] * quantity, 1),
    }
    logs = pd.concat([logs, pd.DataFrame([new_row])], ignore_index=True)
    logs.to_csv(LOGS_PATH, index=False)
    return logs


def delete_log_entry(index):
    logs = load_logs()
    logs = logs.drop(index=index).reset_index(drop=True)
    logs.to_csv(LOGS_PATH, index=False)
    return logs


def get_daily_totals(logs, day):
    day_logs = logs[logs["date"] == day]
    totals = {
        "calories": day_logs["calories"].sum(),
        "protein_g": day_logs["protein_g"].sum(),
        "carbs_g": day_logs["carbs_g"].sum(),
        "fat_g": day_logs["fat_g"].sum(),
    }
    return totals, day_logs


# ---------- Profile / Goals ----------

DEFAULT_PROFILE = {
    "name": "User",
    "weight_kg": 70,
    "height_cm": 170,
    "age": 25,
    "sex": "Male",
    "activity_level": "Moderately Active",
    "goal": "Maintain",
    "goal_calories": 2200,
    "goal_protein": 120,
    "goal_carbs": 250,
    "goal_fat": 70,
}

ACTIVITY_MULTIPLIERS = {
    "Sedentary": 1.2,
    "Lightly Active": 1.375,
    "Moderately Active": 1.55,
    "Very Active": 1.725,
    "Extremely Active": 1.9,
}

GOAL_ADJUSTMENT = {
    "Lose Weight": -500,
    "Maintain": 0,
    "Gain Muscle": 300,
}


def load_profile():
    if os.path.exists(PROFILE_PATH):
        df = pd.read_csv(PROFILE_PATH)
        if not df.empty:
            return df.iloc[0].to_dict()
    return DEFAULT_PROFILE.copy()


def save_profile(profile_dict):
    df = pd.DataFrame([profile_dict])
    df.to_csv(PROFILE_PATH, index=False)


def calculate_bmr_tdee(weight_kg, height_cm, age, sex, activity_level):
    """Mifflin-St Jeor equation for BMR, then scaled to TDEE by activity level."""
    if sex == "Male":
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    tdee = bmr * ACTIVITY_MULTIPLIERS[activity_level]
    return round(bmr), round(tdee)


def calculate_goals(weight_kg, height_cm, age, sex, activity_level, goal):
    bmr, tdee = calculate_bmr_tdee(weight_kg, height_cm, age, sex, activity_level)
    target_calories = tdee + GOAL_ADJUSTMENT[goal]
    # Protein: ~1.6g/kg bodyweight (evidence-based range for active adults 1.2-2.2g/kg)
    protein = round(weight_kg * 1.6)
    fat = round((target_calories * 0.25) / 9)  # 25% of calories from fat
    remaining_cals = target_calories - (protein * 4) - (fat * 9)
    carbs = round(max(remaining_cals, 0) / 4)
    return {
        "bmr": bmr,
        "tdee": tdee,
        "goal_calories": round(target_calories),
        "goal_protein": protein,
        "goal_carbs": carbs,
        "goal_fat": fat,
    }


# ---------- Recipe suggestion ----------

def suggest_recipes(available_ingredients, recipes_df, min_match_pct=0.0):
    """
    Rank recipes by how many of their ingredients the user already has.
    available_ingredients: list of food_name strings the user has at home.
    Returns a DataFrame sorted by match percentage, with columns for matched/missing ingredients.
    """
    available_set = set(available_ingredients)
    results = []
    for _, row in recipes_df.iterrows():
        required = set(row["ingredients_list"])
        matched = required & available_set
        missing = required - available_set
        match_pct = len(matched) / len(required) if required else 0
        results.append({
            "recipe_name": row["recipe_name"],
            "match_pct": round(match_pct * 100, 1),
            "matched_ingredients": ", ".join(sorted(matched)) if matched else "-",
            "missing_ingredients": ", ".join(sorted(missing)) if missing else "None",
            "num_missing": len(missing),
            "calories": row["calories"],
            "protein_g": row["protein_g"],
            "carbs_g": row["carbs_g"],
            "fat_g": row["fat_g"],
            "prep_time_min": row["prep_time_min"],
            "instructions": row["instructions"],
        })
    df = pd.DataFrame(results)
    df = df[df["match_pct"] >= min_match_pct]
    df = df.sort_values(by=["match_pct", "num_missing"], ascending=[False, True]).reset_index(drop=True)
    return df
