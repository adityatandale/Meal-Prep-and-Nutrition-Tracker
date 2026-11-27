# Meal Prep & Nutrition Tracker

A Streamlit web app for planning meals, tracking daily calories/macros, and getting
recipe suggestions based on what you already have at home.

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at `http://localhost:8501`.

## Structure

- `app.py` — UI and page logic (Dashboard, Log a Meal, Recipe Suggestions, Food Database, Profile & Goals)
- `utils.py` — data logic: loading/saving CSVs, BMR/TDEE calculation, recipe matching
- `data/foods.csv` — 36-item nutrition database (calories/protein/carbs/fat per serving)
- `data/recipes.csv` — 12 recipes with ingredient lists, macros, and instructions
- `data/logs.csv` — created automatically the first time you log a meal (your history)
- `data/profile.csv` — created automatically when you save your profile/goals

## How it works

**Profile & Goals**: enter weight, height, age, sex, activity level, and a goal
(lose weight / maintain / gain muscle). Uses the Mifflin-St Jeor equation for BMR,
scales by activity level for TDEE, then applies a ±500 kcal adjustment for the goal.
Protein target is 1.6g/kg bodyweight; fat is 25% of calories; carbs fill the remainder.
You can also skip this and enter targets manually.

**Log a Meal**: pick a food, a quantity in servings, and a meal type. Nutrition is
calculated automatically and appended to your log.

**Dashboard**: shows today's (or any date's) totals against your goals with progress
bars, a macro breakdown chart, and a 7-day calorie trend.

**Recipe Suggestions**: select the ingredients you have at home, and it ranks all
recipes by percentage of ingredients matched, showing what's missing for each.

## Notes / limitations

- Data is stored in local CSV files, not a database — fine for single-user local use,
  not built for concurrent multi-user access.
- The food and recipe databases are a fixed starter set (36 foods, 12 recipes).
  Add rows to `data/foods.csv` / `data/recipes.csv` to extend them — no code changes needed.
- BMR/TDEE is an estimate, not a medical calculation. Treat the auto-generated goals
  as a starting point, not a prescription.
