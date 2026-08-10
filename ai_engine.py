"""
AI Tracking & Intelligence Engine
Local heuristics & algorithm modules for Discipline Management:
- Transparent Daily Discipline Score Calculation
- 🌱 MY LIFE TREE Gamification & Mineral Engine (Starts at SEED 🌱 0/NIL)
- Automatic Schedule Generator (Time Blocking)
- Procrastination Detection & Task Decomposition Alerts
- AI Life Coach Performance Insights
- Smart 7-Day Meal Plan Generator
- Impulse Purchase Avoidance Advisor
"""

from datetime import datetime, date, timedelta
import json
import random
from database import get_db_connection, get_current_user_id

def calculate_life_tree_state(date_str=None, user_id=None):
    if not date_str:
        date_str = date.today().isoformat()
    if not user_id:
        user_id = get_current_user_id()

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get user discipline streak
    cursor.execute("SELECT discipline_streak FROM gamification WHERE user_id = ?;", (user_id,))
    g_row = cursor.fetchone()
    streak = g_row[0] if g_row else 0

    # Calculate streak multiplier
    if streak >= 90: mult = 2.0
    elif streak >= 60: mult = 1.8
    elif streak >= 30: mult = 1.6
    elif streak >= 14: mult = 1.4
    elif streak >= 7: mult = 1.25
    elif streak >= 3: mult = 1.1
    else: mult = 1.0

    # Fetch daily achievements & logs for today for user
    cursor.execute("""
        SELECT da.*, COALESCE(al.status, 'none') as status, COALESCE(al.note, '') as note
        FROM daily_achievements da
        LEFT JOIN achievement_logs al ON da.id = al.achievement_id AND al.date_str = ? AND al.user_id = ?;
    """, (date_str, user_id))

    achievements = [dict(r) for r in cursor.fetchall()]

    total_max_water = sum(a["water_reward"] for a in achievements) or 100
    water_earned = 0
    minerals = {
        "strength": 50,
        "learning": 50,
        "energy": 50,
        "vitality": 50,
        "mind": 50,
        "discipline": 50
    }

    for a in achievements:
        st = a["status"]
        m_name = a["mineral"]
        w_val = a["water_reward"]
        m_val = a["mineral_reward"]

        if st == 'full':
            water_earned += w_val
            if m_name in minerals:
                minerals[m_name] += m_val * 2
        elif st == 'partial':
            water_earned += int(w_val * 0.5)
            if m_name in minerals:
                minerals[m_name] += m_val

    for k in minerals:
        minerals[k] = min(100, max(0, minerals[k]))

    overall_health = round(sum(minerals.values()) / len(minerals), 1)

    top_mineral = max(minerals, key=minerals.get)
    if minerals[top_mineral] - min(minerals.values()) < 10:
        tree_type = "Life Tree"
        tree_name = "Personal Life Tree 🌳"
    elif top_mineral == "strength":
        tree_type = "Oak Tree"
        tree_name = "Strong Oak Tree 🪵"
    elif top_mineral == "learning":
        tree_type = "Knowledge Tree"
        tree_name = "Wisdom Tree 📚"
    elif top_mineral == "mind":
        tree_type = "Peace Tree"
        tree_name = "Tranquil Peace Tree 🧘"
    elif top_mineral == "discipline":
        tree_type = "Prosperity Tree"
        tree_name = "Golden Discipline Tree 🌟"
    else:
        tree_type = "Life Tree"
        tree_name = "Vitality Life Tree 🌿"

    # Stage level based on streak & achievements
    if streak >= 90:
        stage = "Legendary Tree"
        stage_level = 6
    elif streak >= 30:
        stage = "Healthy Tree"
        stage_level = 5
    elif streak >= 14:
        stage = "Growing Tree"
        stage_level = 4
    elif streak >= 7:
        stage = "Young Plant"
        stage_level = 3
    elif streak >= 3:
        stage = "Sprout"
        stage_level = 2
    else:
        stage = "Seed"
        stage_level = 1

    # Update DB
    cursor.execute("SELECT id FROM life_tree WHERE user_id = ?;", (user_id,))
    lt_row = cursor.fetchone()
    if lt_row:
        cursor.execute("""
            UPDATE life_tree SET 
                tree_name = ?, tree_type = ?, stage = ?, stage_level = ?, 
                health_pct = ?, water_earned = ?, water_target = ?, streak_multiplier = ?, 
                minerals_json = ?, last_updated = CURRENT_TIMESTAMP
            WHERE user_id = ?;
        """, (tree_name, tree_type, stage, stage_level, overall_health, water_earned, total_max_water, mult, json.dumps(minerals), user_id))
    else:
        cursor.execute("""
            INSERT INTO life_tree (user_id, tree_name, tree_type, stage, stage_level, health_pct, water_earned, water_target, streak_multiplier, minerals_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (user_id, tree_name, tree_type, stage, stage_level, overall_health, water_earned, total_max_water, mult, json.dumps(minerals)))

    conn.commit()
    conn.close()

    return {
        "tree_name": tree_name,
        "tree_type": tree_type,
        "stage": stage,
        "stage_level": stage_level,
        "health_pct": overall_health,
        "water_earned": water_earned,
        "water_target": total_max_water,
        "streak_multiplier": mult,
        "streak_days": streak,
        "minerals": minerals,
        "achievements": achievements
    }

def calculate_discipline_score(date_str=None, user_id=None):
    if not date_str:
        date_str = date.today().isoformat()
    if not user_id:
        user_id = get_current_user_id()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*), SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) FROM tasks WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    t_row = cursor.fetchone()
    total_tasks = t_row[0] or 0
    completed_tasks = t_row[1] or 0
    tasks_score = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0.0

    cursor.execute("SELECT COUNT(*) FROM habits WHERE type = 'Good' AND user_id = ?;", (user_id,))
    total_good_habits = cursor.fetchone()[0] or 0
    cursor.execute("""
        SELECT COUNT(*) FROM habit_logs hl 
        JOIN habits h ON hl.habit_id = h.id 
        WHERE hl.date_str = ? AND h.type = 'Good' AND hl.completed = 1 AND h.user_id = ?;
    """, (date_str, user_id))
    completed_habits = cursor.fetchone()[0] or 0
    habits_score = (completed_habits / total_good_habits * 100.0) if total_good_habits > 0 else 0.0

    cursor.execute("SELECT daily_water_target_ml FROM users WHERE id = ?;", (user_id,))
    p_row = cursor.fetchone()
    water_target = (p_row[0] if p_row else 3000) or 3000
    cursor.execute("SELECT SUM(amount_ml) FROM water_logs WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    water_logged = cursor.fetchone()[0] or 0
    water_score = min(100.0, (water_logged / water_target) * 100.0)

    cursor.execute("SELECT COUNT(*) FROM workout_logs WHERE date_str = ? AND completed = 1 AND user_id = ?;", (date_str, user_id))
    workout_done = cursor.fetchone()[0] or 0
    workout_score = 100.0 if workout_done > 0 else 0.0

    cursor.execute("SELECT duration_hours, sleep_quality FROM sleep_logs WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    s_row = cursor.fetchone()
    sleep_score = min(100.0, (s_row[0] / 7.5) * 100.0) if (s_row and s_row[0]) else 0.0

    cursor.execute("SELECT daily_focus_target_min FROM users WHERE id = ?;", (user_id,))
    f_target_row = cursor.fetchone()
    f_target = (f_target_row[0] if f_target_row else 180) or 180
    cursor.execute("SELECT SUM(duration_min) FROM focus_sessions WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    f_logged = cursor.fetchone()[0] or 0
    focus_score = min(100.0, (f_logged / f_target) * 100.0)

    cursor.execute("SELECT COUNT(*) FROM avoidance_logs WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    avoidance_breaches = cursor.fetchone()[0] or 0
    avoidance_score = max(0.0, 100.0 - (avoidance_breaches * 20.0))

    conn.close()

    total_score = round(
        (tasks_score * 0.15) +
        (habits_score * 0.15) +
        (water_score * 0.10) +
        (workout_score * 0.15) +
        (sleep_score * 0.15) +
        (focus_score * 0.15) +
        (avoidance_score * 0.15),
        1
    )

    return {
        "overall_score": total_score,
        "breakdown": {
            "tasks": round(tasks_score, 1),
            "habits": round(habits_score, 1),
            "water": round(water_score, 1),
            "workout": round(workout_score, 1),
            "sleep": round(sleep_score, 1),
            "focus": round(focus_score, 1),
            "avoidance": round(avoidance_score, 1)
        }
    }

def auto_generate_daily_schedule(wake_time="06:00", sleep_time="22:30", work_start="09:00", work_end="18:00", date_str=None, user_id=None):
    if not date_str:
        date_str = date.today().isoformat()
    if not user_id:
        user_id = get_current_user_id()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM tasks WHERE date_str = ? AND status = 'Pending' AND user_id = ?;", (date_str, user_id))

    def add_minutes(time_str, mins):
        t = datetime.strptime(time_str, "%H:%M")
        t2 = t + timedelta(minutes=mins)
        return t2.strftime("%H:%M")

    routine = [
        ("Wake Up & Hydration (500ml)", "Sleep", wake_time, 15, "High", "Drink room temp water & light sunlight"),
        ("Morning Workout / Mobility", "Workout", add_minutes(wake_time, 20), 60, "High", "Follow scheduled workout plan"),
        ("Shower & High-Protein Breakfast", "Food", add_minutes(wake_time, 85), 45, "Medium", "Fuel body with clean macros"),
        ("Morning Deep Work Session", "Work", work_start, 180, "High", "Single-tasking, zero distractions"),
        ("Healthy Lunch & Break", "Food", "13:00", 45, "Medium", "Balanced meal & hydration"),
        ("Post-Lunch Refresh Walk", "Health", "13:45", 30, "Low", "15-min walk outside"),
        ("Afternoon Focus Work / Study", "Work", "14:15", 225, "High", "Execute priorities & meetings"),
        ("Evening Exercise / Outdoor Walk", "Workout", work_end, 45, "Medium", "Cardio or light movement"),
        ("Nutritious Dinner", "Food", "19:30", 45, "Medium", "Light evening meal"),
        ("Personal Skill & Reading", "Study", "20:30", 60, "Medium", "Read 15-20 pages"),
        ("Digital Detox & Wind-down", "Personal", "21:30", 60, "High", "No phones/screens, box breathing"),
        ("Sleep Target", "Sleep", sleep_time, 450, "High", "Target 7-8 hours restful sleep")
    ]

    tasks_to_insert = []
    for title, cat, st, dur, prio, notes in routine:
        et = add_minutes(st, dur)
        tasks_to_insert.append((user_id, title, cat, st, et, dur, prio, "Home/Office", notes, "Daily", "Pending", 0, date_str))

    cursor.executemany("""
        INSERT INTO tasks (user_id, title, category, start_time, end_time, duration_min, priority, location, notes, repeat_schedule, status, postpone_count, date_str)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, tasks_to_insert)

    conn.commit()
    conn.close()
    return len(tasks_to_insert)

def detect_procrastination(user_id=None):
    if not user_id:
        user_id = get_current_user_id()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, title, postpone_count FROM tasks WHERE postpone_count >= 3 AND status != 'Completed' AND user_id = ?;", (user_id,))
    procrastinated_tasks = [dict(row) for row in cursor.fetchall()]

    cursor.execute("SELECT app_name, limit_minutes, used_minutes FROM detox_limits WHERE used_minutes > limit_minutes AND user_id = ?;", (user_id,))
    exceeded_apps = [dict(row) for row in cursor.fetchall()]

    conn.close()

    alerts = []
    for task in procrastinated_tasks:
        alerts.append({
            "type": "task_delay",
            "title": task["title"],
            "message": f"Task '{task['title']}' has been postponed {task['postpone_count']} times. Break it into a 5-minute micro-action!",
            "action": "Decompose into smaller steps"
        })

    for app in exceeded_apps:
        alerts.append({
            "type": "detox_limit",
            "title": app["app_name"],
            "message": f"⚠️ You have exceeded your {app['app_name']} screen limit by {app['used_minutes'] - app['limit_minutes']} mins.",
            "action": "Enable App Shield Lock"
        })

    return alerts

def generate_ai_coach_insights(date_str=None, user_id=None):
    if not date_str:
        date_str = date.today().isoformat()
    if not user_id:
        user_id = get_current_user_id()

    disc = calculate_discipline_score(date_str, user_id)
    score = disc["overall_score"]
    tree = calculate_life_tree_state(date_str, user_id)

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT SUM(amount_ml) FROM water_logs WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    water_ml = cursor.fetchone()[0] or 0

    cursor.execute("SELECT count(*) FROM workout_logs WHERE completed = 1 AND user_id = ?;", (user_id,))
    workout_count = cursor.fetchone()[0] or 0

    conn.close()

    insights = []
    insights.append(f"🌱 Life Tree Status: Your tree is currently a '{tree['stage']}' with {tree['health_pct']}% health and a {tree['streak_multiplier']}× streak boost!")

    if score >= 85:
        insights.append("🔥 Peak Discipline State! You are performing in the top tier of consistency today.")
    elif score >= 50:
        insights.append("⚡ Good momentum! Complete daily achievements to nourish your tree and level up your discipline score.")
    else:
        insights.append("🌱 Fresh Journey! Start completing your daily checklist to earn water and minerals for your Life Tree.")

    return {
        "discipline_score": score,
        "tree": tree,
        "status": "Exceptional" if score >= 85 else ("Solid" if score >= 50 else "Fresh Seed"),
        "insights": insights
    }

def generate_smart_meal_plan(target_calories=2200, diet_type="High-Protein"):
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    plan = {}

    options = {
        "Breakfast": [
            {"name": "Oatmeal with Whey, Almonds & Banana", "cals": 550, "p": 38, "c": 65, "f": 12},
            {"name": "Scrambled Eggs with Avocado & Whole Grain Toast", "cals": 520, "p": 32, "c": 40, "f": 22},
            {"name": "Greek Yogurt Bowl with Berries & Chia Seeds", "cals": 480, "p": 35, "c": 45, "f": 10}
        ],
        "Lunch": [
            {"name": "Grilled Chicken Breast with Quinoa & Steamed Broccoli", "cals": 650, "p": 52, "c": 55, "f": 14},
            {"name": "Brown Rice Bowl with Paneer / Tofu & Mixed Vegetables", "cals": 620, "p": 36, "c": 68, "f": 18},
            {"name": "Salmon Fillet with Sweet Potato & Asparagus", "cals": 680, "p": 48, "c": 50, "f": 24}
        ],
        "Snack": [
            {"name": "Apple Slices with 2 tbsp Peanut Butter & Green Tea", "cals": 280, "p": 9, "c": 30, "f": 14},
            {"name": "Protein Shake with Mixed Berries", "cals": 250, "p": 30, "c": 20, "f": 3},
            {"name": "Handful of Mixed Nuts & Boiled Egg", "cals": 300, "p": 14, "c": 10, "f": 22}
        ],
        "Dinner": [
            {"name": "Multigrain Chapati with Palak Paneer & Cucumber Salad", "cals": 580, "p": 30, "c": 60, "f": 18},
            {"name": "Lean Turkey / Chicken Stir-fry with Bell Peppers & Rice", "cals": 600, "p": 46, "c": 52, "f": 14},
            {"name": "Lentil Soup (Dal) with Brown Rice & Sautéed Spinach", "cals": 540, "p": 26, "c": 75, "f": 8}
        ]
    }

    for idx, day in enumerate(days):
        b = options["Breakfast"][idx % 3]
        l = options["Lunch"][idx % 3]
        s = options["Snack"][idx % 3]
        d = options["Dinner"][idx % 3]

        total_cals = b["cals"] + l["cals"] + s["cals"] + d["cals"]
        total_p = b["p"] + l["p"] + s["p"] + d["p"]

        plan[day] = {
            "breakfast": b,
            "lunch": l,
            "snack": s,
            "dinner": d,
            "totals": {"calories": total_cals, "protein_g": total_p}
        }

    return plan

def evaluate_impulse_purchase(item_name, price, is_needed, is_budgeted, is_urgent):
    score = 0
    if is_needed: score += 40
    if is_budgeted: score += 40
    if is_urgent: score += 20

    if score >= 80:
        decision = "APPROVED ✅"
        advice = f"Purchase for '{item_name}' (₹{price}) aligns with your financial plan."
    elif score >= 50:
        decision = "WAIT 24-48 HOURS ⏳"
        advice = f"Consider waiting 48 hours before purchasing '{item_name}'. If you still want it, check your budget limits."
    else:
        decision = "REJECTED ❌"
        advice = f"Impulse buy detected! Save ₹{price} towards your monthly savings goal instead."

    return {
        "item": item_name,
        "price": price,
        "decision": decision,
        "advice": advice,
        "financial_score": score
    }
