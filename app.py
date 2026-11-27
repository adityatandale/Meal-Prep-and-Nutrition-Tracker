"""
Meal Prep & Nutrition Tracker
A Streamlit web app for planning meals, tracking daily nutrition, and getting
recipe suggestions based on ingredients you already have at home.

Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
from datetime import date
import utils

st.set_page_config(page_title="Meal Prep & Nutrition Tracker", page_icon="🥗", layout="wide")


# ---------------- Session state / data loading ----------------

@st.cache_data
def get_foods():
    return utils.load_foods()


@st.cache_data
def get_recipes():
    return utils.load_recipes()


foods_df = get_foods()
recipes_df = get_recipes()

if "profile" not in st.session_state:
    st.session_state.profile = utils.load_profile()

profile = st.session_state.profile


# ---------------- Sidebar navigation ----------------

st.sidebar.title("🥗 Meal Prep Tracker")
st.sidebar.caption(f"Welcome, {profile['name']}")
page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "Log a Meal", "Recipe Suggestions", "Food Database", "Profile & Goals"],
)

st.sidebar.divider()
st.sidebar.markdown(
    "**Daily Goals**\n\n"
    f"Calories: {profile['goal_calories']} kcal\n\n"
    f"Protein: {profile['goal_protein']} g\n\n"
    f"Carbs: {profile['goal_carbs']} g\n\n"
    f"Fat: {profile['goal_fat']} g"
)


# ================= DASHBOARD =================
if page == "Dashboard":
    st.title("Dashboard")

    logs = utils.load_logs()
    selected_day = st.date_input("Select date", value=date.today())

    totals, day_logs = utils.get_daily_totals(logs, selected_day)

    col1, col2, col3, col4 = st.columns(4)
    metrics = [
        ("Calories", totals["calories"], profile["goal_calories"], "kcal"),
        ("Protein", totals["protein_g"], profile["goal_protein"], "g"),
        ("Carbs", totals["carbs_g"], profile["goal_carbs"], "g"),
        ("Fat", totals["fat_g"], profile["goal_fat"], "g"),
    ]
    for col, (label, value, goal, unit) in zip([col1, col2, col3, col4], metrics):
        with col:
            st.metric(label, f"{value:.0f} {unit}", f"{value - goal:+.0f} vs goal")
            pct = min(value / goal, 1.0) if goal else 0
            st.progress(pct)

    st.divider()

    if day_logs.empty:
        st.info("No meals logged for this date yet. Go to **Log a Meal** to add your first entry.")
    else:
        st.subheader(f"Meals logged on {selected_day}")
        for meal_type in ["Breakfast", "Lunch", "Dinner", "Snack"]:
            meal_rows = day_logs[day_logs["meal_type"] == meal_type]
            if not meal_rows.empty:
                st.markdown(f"**{meal_type}**")
                display_cols = ["food_name", "quantity_servings", "calories", "protein_g", "carbs_g", "fat_g"]
                st.dataframe(meal_rows[display_cols].reset_index(drop=True), use_container_width=True, hide_index=True)

        st.subheader("Macro Breakdown")
        macro_df = pd.DataFrame({
            "Macro": ["Protein", "Carbs", "Fat"],
            "Grams": [totals["protein_g"], totals["carbs_g"], totals["fat_g"]],
        })
        st.bar_chart(macro_df.set_index("Macro"))

    # Weekly trend
    st.divider()
    st.subheader("Last 7 Days Calorie Trend")
    if not logs.empty:
        logs_copy = logs.copy()
        logs_copy["date"] = pd.to_datetime(logs_copy["date"])
        daily_cals = logs_copy.groupby(logs_copy["date"].dt.date)["calories"].sum().tail(7)
        if not daily_cals.empty:
            st.line_chart(daily_cals)
        else:
            st.caption("Log meals across a few days to see your trend here.")
    else:
        st.caption("Log meals across a few days to see your trend here.")


# ================= LOG A MEAL =================
elif page == "Log a Meal":
    st.title("Log a Meal")
    st.caption("Search the food database and log what you ate.")

    col1, col2 = st.columns([2, 1])
    with col1:
        category_filter = st.selectbox("Filter by category", ["All"] + sorted(foods_df["category"].unique().tolist()))
        filtered_foods = foods_df if category_filter == "All" else foods_df[foods_df["category"] == category_filter]
        food_name = st.selectbox("Choose a food", filtered_foods["food_name"].tolist())

    food_row = foods_df[foods_df["food_name"] == food_name].iloc[0]

    with col2:
        st.markdown(f"**Per serving ({food_row['serving_size_g']}g)**")
        st.write(f"Calories: {food_row['calories']} kcal")
        st.write(f"Protein: {food_row['protein_g']} g")
        st.write(f"Carbs: {food_row['carbs_g']} g")
        st.write(f"Fat: {food_row['fat_g']} g")

    col3, col4, col5 = st.columns(3)
    with col3:
        log_date = st.date_input("Date", value=date.today(), key="log_date")
    with col4:
        meal_type = st.selectbox("Meal", ["Breakfast", "Lunch", "Dinner", "Snack"])
    with col5:
        quantity = st.number_input("Servings", min_value=0.25, max_value=20.0, value=1.0, step=0.25)

    st.markdown(
        f"This entry adds **{food_row['calories'] * quantity:.0f} kcal**, "
        f"**{food_row['protein_g'] * quantity:.0f}g protein**, "
        f"**{food_row['carbs_g'] * quantity:.0f}g carbs**, "
        f"**{food_row['fat_g'] * quantity:.0f}g fat**."
    )

    if st.button("Add to Log", type="primary"):
        utils.save_log_entry(log_date, meal_type, food_name, quantity, food_row)
        st.success(f"Logged {quantity} serving(s) of {food_name} for {meal_type} on {log_date}.")

    st.divider()
    st.subheader("Recent Entries")
    logs = utils.load_logs()
    if not logs.empty:
        recent = logs.tail(10).sort_index(ascending=False)
        st.dataframe(recent, use_container_width=True, hide_index=True)

        del_index = st.selectbox(
            "Select a row index to delete (see left-most column above)",
            options=logs.index.tolist()[::-1],
            format_func=lambda i: f"{i}: {logs.loc[i, 'food_name']} on {logs.loc[i, 'date']}",
        )
        if st.button("Delete selected entry"):
            utils.delete_log_entry(del_index)
            st.success("Entry deleted. Refresh the page to see the updated log.")
    else:
        st.caption("No entries logged yet.")


# ================= RECIPE SUGGESTIONS =================
elif page == "Recipe Suggestions":
    st.title("Recipe Suggestions")
    st.caption("Select the ingredients you already have at home. We'll rank recipes by how well they match.")

    all_ingredients = sorted(set(i for lst in recipes_df["ingredients_list"] for i in lst))
    have_ingredients = st.multiselect("Ingredients you have at home", all_ingredients)

    min_match = st.slider("Minimum match percentage", 0, 100, 30, step=10)

    if have_ingredients:
        matches = utils.suggest_recipes(have_ingredients, recipes_df, min_match_pct=min_match)
        if matches.empty:
            st.warning("No recipes meet that match threshold. Try lowering it or adding more ingredients.")
        else:
            for _, row in matches.iterrows():
                with st.expander(f"{row['recipe_name']} — {row['match_pct']:.0f}% match, {row['calories']} kcal, {row['prep_time_min']} min"):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.write(f"**Matched ingredients:** {row['matched_ingredients']}")
                        st.write(f"**Missing ingredients:** {row['missing_ingredients']}")
                    with c2:
                        st.write(f"Calories: {row['calories']} kcal | Protein: {row['protein_g']}g | Carbs: {row['carbs_g']}g | Fat: {row['fat_g']}g")
                    st.markdown(f"**Instructions:** {row['instructions']}")
    else:
        st.info("Select at least one ingredient above to see matching recipes.")

    st.divider()
    st.subheader("Full Recipe Library")
    display_recipes = recipes_df.drop(columns=["ingredients_list"])
    st.dataframe(display_recipes, use_container_width=True, hide_index=True)


# ================= FOOD DATABASE =================
elif page == "Food Database":
    st.title("Food Database")
    st.caption("Reference nutrition values used throughout the app.")

    search = st.text_input("Search food by name")
    display_df = foods_df.copy()
    if search:
        display_df = display_df[display_df["food_name"].str.contains(search, case=False)]

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Compare foods")
    compare_foods = st.multiselect("Pick 2-5 foods to compare", foods_df["food_name"].tolist())
    if len(compare_foods) >= 2:
        compare_df = foods_df[foods_df["food_name"].isin(compare_foods)].set_index("food_name")
        st.bar_chart(compare_df[["calories", "protein_g", "carbs_g", "fat_g"]])


# ================= PROFILE & GOALS =================
elif page == "Profile & Goals":
    st.title("Profile & Goals")
    st.caption("Set your details to auto-calculate daily targets, or set custom goals manually.")

    tab1, tab2 = st.tabs(["Auto-Calculate from Profile", "Manual Goal Entry"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Name", value=profile["name"])
            weight = st.number_input("Weight (kg)", min_value=30.0, max_value=250.0, value=float(profile["weight_kg"]))
            height = st.number_input("Height (cm)", min_value=100.0, max_value=250.0, value=float(profile["height_cm"]))
        with col2:
            age = st.number_input("Age", min_value=10, max_value=100, value=int(profile["age"]))
            sex = st.selectbox("Sex", ["Male", "Female"], index=["Male", "Female"].index(profile["sex"]))
            activity = st.selectbox(
                "Activity Level",
                list(utils.ACTIVITY_MULTIPLIERS.keys()),
                index=list(utils.ACTIVITY_MULTIPLIERS.keys()).index(profile["activity_level"]),
            )
        goal = st.selectbox(
            "Goal",
            list(utils.GOAL_ADJUSTMENT.keys()),
            index=list(utils.GOAL_ADJUSTMENT.keys()).index(profile["goal"]),
        )

        if st.button("Calculate & Save Goals", type="primary"):
            calc = utils.calculate_goals(weight, height, age, sex, activity, goal)
            new_profile = {
                "name": name, "weight_kg": weight, "height_cm": height, "age": age,
                "sex": sex, "activity_level": activity, "goal": goal,
                "goal_calories": calc["goal_calories"], "goal_protein": calc["goal_protein"],
                "goal_carbs": calc["goal_carbs"], "goal_fat": calc["goal_fat"],
            }
            utils.save_profile(new_profile)
            st.session_state.profile = new_profile
            st.success(
                f"Goals updated. BMR: {calc['bmr']} kcal, TDEE: {calc['tdee']} kcal, "
                f"Target: {calc['goal_calories']} kcal/day."
            )
            st.rerun()

    with tab2:
        st.write("Prefer to set your own numbers? Enter them directly below.")
        m_cal = st.number_input("Daily Calorie Goal (kcal)", min_value=800, max_value=6000, value=int(profile["goal_calories"]))
        m_pro = st.number_input("Daily Protein Goal (g)", min_value=0, max_value=400, value=int(profile["goal_protein"]))
        m_carb = st.number_input("Daily Carb Goal (g)", min_value=0, max_value=800, value=int(profile["goal_carbs"]))
        m_fat = st.number_input("Daily Fat Goal (g)", min_value=0, max_value=300, value=int(profile["goal_fat"]))

        if st.button("Save Manual Goals"):
            new_profile = dict(profile)
            new_profile.update({
                "goal_calories": m_cal, "goal_protein": m_pro,
                "goal_carbs": m_carb, "goal_fat": m_fat,
            })
            utils.save_profile(new_profile)
            st.session_state.profile = new_profile
            st.success("Manual goals saved.")
            st.rerun()
