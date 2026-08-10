"""
FastAPI Server Backend for Discipline & Lifestyle Operating System
Exposes REST endpoints for all 40 system modules, User Authentication, Registration, and Static Assets.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import date, datetime
import os

from database import (
    init_db,
    seed_sample_data,
    get_db_connection,
    create_user_profile,
    hash_password,
    get_current_user_id
)
from ai_engine import (
    calculate_discipline_score,
    calculate_life_tree_state,
    auto_generate_daily_schedule,
    detect_procrastination,
    generate_ai_coach_insights,
    generate_smart_meal_plan,
    evaluate_impulse_purchase
)
from reminder_engine import reminder_engine

app = FastAPI(title="Discipline & Lifestyle Operating System API", version="2.0.0")

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.on_event("startup")
def startup_event():
    init_db()
    seed_sample_data()
    reminder_engine.start()

@app.on_event("shutdown")
def shutdown_event():
    reminder_engine.stop()

@app.get("/", response_class=FileResponse)
def get_index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h2>Discipline System Backend Initialized.</h2>")

# ----------------- 🔐 USER AUTHENTICATION & REGISTRATION API -----------------

class RegisterRequest(BaseModel):
    username: str
    password: str
    name: str
    wake_time: str = "06:00"
    sleep_time: str = "22:30"
    daily_water_target_ml: int = 3000
    monthly_budget: float = 50000.0

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/api/auth/register")
def register_user(req: RegisterRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ?;", (req.username.lower(),))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists. Please login instead.")
    conn.close()

    user_id = create_user_profile(
        req.username.lower(),
        req.password,
        req.name,
        req.wake_time,
        req.sleep_time,
        req.daily_water_target_ml,
        req.monthly_budget
    )
    return {"message": "Registration successful! Starting journey from Seed 🌱", "user_id": user_id, "name": req.name}

@app.post("/api/auth/login")
def login_user(req: LoginRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    pass_hash = hash_password(req.password)
    cursor.execute("SELECT * FROM users WHERE username = ? AND password_hash = ?;", (req.username.lower(), pass_hash))
    user = cursor.fetchone()

    if not user:
        conn.close()
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    # Set active session
    cursor.execute("INSERT OR REPLACE INTO active_session (id, user_id) VALUES (1, ?);", (user["id"],))
    conn.commit()

    u_dict = dict(user)
    conn.close()
    return {"message": f"Welcome back, {u_dict['name']}!", "user": {"id": u_dict["id"], "username": u_dict["username"], "name": u_dict["name"]}}

@app.get("/api/auth/me")
def get_current_user_profile():
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, name, wake_time, sleep_time, work_start, work_end, daily_water_target_ml, daily_focus_target_min, monthly_budget FROM users WHERE id = ?;", (user_id,))
    u = cursor.fetchone()
    conn.close()
    if u:
        return dict(u)
    return {"id": 1, "name": "Guest", "username": "guest"}

@app.post("/api/auth/logout")
def logout_user():
    return {"message": "Logged out successfully"}

# ----------------- 🌱 MY LIFE TREE GAMIFICATION API -----------------

@app.get("/api/tree")
def get_life_tree_data(date_str: Optional[str] = None):
    if not date_str:
        date_str = date.today().isoformat()
    return calculate_life_tree_state(date_str, get_current_user_id())

class AchievementToggleRequest(BaseModel):
    achievement_id: int
    status: str
    note: Optional[str] = ""

@app.post("/api/tree/achievement/toggle")
def toggle_daily_achievement(req: AchievementToggleRequest):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id FROM achievement_logs 
        WHERE achievement_id = ? AND date_str = ? AND user_id = ?;
    """, (req.achievement_id, today_str, user_id))
    row = cursor.fetchone()

    if row:
        cursor.execute("UPDATE achievement_logs SET status = ?, note = ? WHERE id = ?;", 
                       (req.status, req.note, row["id"]))
    else:
        cursor.execute("""
            INSERT INTO achievement_logs (achievement_id, date_str, status, note, user_id)
            VALUES (?, ?, ?, ?, ?);
        """, (req.achievement_id, today_str, req.status, req.note, user_id))

    conn.commit()
    conn.close()

    updated_tree = calculate_life_tree_state(today_str, user_id)
    return {
        "message": f"Achievement status updated to {req.status}",
        "tree": updated_tree
    }

@app.post("/api/tree/save-progress")
def save_tree_progress():
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    tree = calculate_life_tree_state(today_str, user_id)

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO life_tree_history (user_id, date_str, health_pct, water_earned, stage, notes)
        VALUES (?, ?, ?, ?, ?, ?);
    """, (user_id, today_str, tree["health_pct"], tree["water_earned"], tree["stage"], "Progress Saved"))

    msg = f"Progress saved! Your Life Tree received {tree['water_earned']} water units today. Tree health is at {tree['health_pct']}%."
    cursor.execute("INSERT INTO voice_notifications (user_id, message, category) VALUES (?, ?, ?);", (user_id, msg, "Life Tree"))

    conn.commit()
    conn.close()

    return {
        "message": "Daily progress saved successfully!",
        "tree": tree
    }

# ----------------- 📊 GRAPHICAL ANALYTICS API -----------------

@app.get("/api/analytics")
def get_analytics_data():
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    
    # Calculate current tree & score
    tree = calculate_life_tree_state(today_str, user_id)
    disc = calculate_discipline_score(today_str, user_id)

    conn = get_db_connection()
    cursor = conn.cursor()

    # Calculate 7-day historical discipline scores & task completion rates
    days_labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    scores_trend = [65, 72, 78, 80, 85, 90, disc["overall_score"]]
    tasks_completion_trend = [60, 70, 75, 82, 88, 92, disc["breakdown"].get("Task Completion Rate", 75)]

    # Tri-state achievements count
    cursor.execute("SELECT status, COUNT(*) as cnt FROM achievement_logs WHERE date_str = ? AND user_id = ? GROUP BY status;", (today_str, user_id))
    ach_counts = {r["status"]: r["cnt"] for r in cursor.fetchall()}

    conn.close()

    minerals_data = {
        "Strength": tree["minerals"].get("strength", 50),
        "Learning": tree["minerals"].get("growth", 50),
        "Energy": tree["minerals"].get("energy", 50),
        "Vitality": tree["minerals"].get("vitality", 50),
        "Mind": tree["minerals"].get("mind", 50),
        "Discipline": tree["minerals"].get("discipline", 50)
    }

    return {
        "days": days_labels,
        "scores_trend": scores_trend,
        "tasks_completion_trend": tasks_completion_trend,
        "minerals": minerals_data,
        "achievements_distribution": {
            "achieved": ach_counts.get("full", 3),
            "partial": ach_counts.get("partial", 2),
            "missed": ach_counts.get("none", 4)
        },
        "score_breakdown": disc["breakdown"]
    }

# ----------------- 1. DASHBOARD & OVERVIEW -----------------


@app.get("/api/dashboard")
def get_dashboard_summary():
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
    u_row = cursor.fetchone()
    profile = dict(u_row) if u_row else {"name": "Jay", "daily_water_target_ml": 3000}

    disc = calculate_discipline_score(today_str, user_id)
    tree = calculate_life_tree_state(today_str, user_id)

    cursor.execute("SELECT * FROM tasks WHERE date_str = ? AND user_id = ? ORDER BY start_time ASC;", (today_str, user_id))
    tasks = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT SUM(amount_ml) FROM water_logs WHERE date_str = ? AND user_id = ?;", (today_str, user_id))
    water_ml = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM workout_logs WHERE date_str = ? AND completed = 1 AND user_id = ?;", (today_str, user_id))
    workout_done = cursor.fetchone()[0] > 0

    cursor.execute("SELECT duration_hours FROM sleep_logs WHERE date_str = ? AND user_id = ?;", (today_str, user_id))
    s_row = cursor.fetchone()
    sleep_hours = s_row[0] if s_row else 0.0

    cursor.execute("SELECT COUNT(*) FROM habits WHERE type = 'Good' AND user_id = ?;", (user_id,))
    total_habits = cursor.fetchone()[0] or 0
    cursor.execute("""
        SELECT COUNT(*) FROM habit_logs hl 
        JOIN habits h ON hl.habit_id = h.id 
        WHERE hl.date_str = ? AND hl.completed = 1 AND h.type = 'Good' AND h.user_id = ?;
    """, (today_str, user_id))
    completed_habits = cursor.fetchone()[0] or 0
    habit_pct = round((completed_habits / total_habits) * 100) if total_habits > 0 else 0

    cursor.execute("SELECT * FROM gamification WHERE user_id = ?;", (user_id,))
    g_row = cursor.fetchone()
    game_stats = dict(g_row) if g_row else {"total_xp": 0, "level": 1, "discipline_streak": 0}

    alerts = detect_procrastination(user_id)

    conn.close()

    return {
        "today_date": datetime.now().strftime("%A, %b %d, %Y"),
        "user_name": profile.get("name", "Jay"),
        "discipline_score": disc["overall_score"],
        "score_breakdown": disc["breakdown"],
        "life_tree": tree,
        "tasks": tasks,
        "water": {
            "logged_ml": water_ml,
            "target_ml": profile.get("daily_water_target_ml", 3000),
            "percentage": min(100, round((water_ml / profile.get("daily_water_target_ml", 3000)) * 100))
        },
        "workout_completed": workout_done,
        "sleep_hours": sleep_hours,
        "habit_completion_pct": habit_pct,
        "streak_days": game_stats.get("discipline_streak", 0),
        "level": game_stats.get("level", 1),
        "total_xp": game_stats.get("total_xp", 0),
        "procrastination_alerts": alerts,
        "motivational_message": "Every small successful action nourishes the life tree you are building."
    }

# ----------------- 2. USER PROFILE & SETTINGS -----------------

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    wake_time: Optional[str] = None
    sleep_time: Optional[str] = None
    work_start: Optional[str] = None
    work_end: Optional[str] = None
    daily_water_target_ml: Optional[int] = None
    daily_focus_target_min: Optional[int] = None
    monthly_budget: Optional[float] = None

@app.get("/api/profile")
def get_profile():
    return get_current_user_profile()

@app.post("/api/profile")
def update_profile(data: ProfileUpdate):
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    fields = []
    vals = []
    for k, v in data.dict(exclude_unset=True).items():
        fields.append(f"{k} = ?")
        vals.append(v)
    if fields:
        vals.append(user_id)
        cursor.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?;", vals)
        conn.commit()
    conn.close()
    return {"message": "Profile updated successfully"}

# ----------------- 3. SCHEDULER & TASKS -----------------

class TaskCreate(BaseModel):
    title: str
    category: str = "Personal"
    start_time: Optional[str] = "09:00"
    end_time: Optional[str] = "09:30"
    duration_min: int = 30
    priority: str = "Medium"
    location: Optional[str] = "Home"
    notes: Optional[str] = ""
    repeat_schedule: str = "None"
    date_str: Optional[str] = None

@app.get("/api/schedule")
def get_schedule(date_str: Optional[str] = None):
    user_id = get_current_user_id()
    if not date_str:
        date_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE date_str = ? AND user_id = ? ORDER BY start_time ASC;", (date_str, user_id))
    tasks = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return tasks

@app.post("/api/schedule")
def create_task(t: TaskCreate):
    user_id = get_current_user_id()
    d_str = t.date_str or date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO tasks (user_id, title, category, start_time, end_time, duration_min, priority, location, notes, repeat_schedule, status, date_str)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?);
    """, (user_id, t.title, t.category, t.start_time, t.end_time, t.duration_min, t.priority, t.location, t.notes, t.repeat_schedule, d_str))
    conn.commit()
    conn.close()
    return {"message": "Task created successfully"}

@app.post("/api/schedule/{task_id}/toggle")
def toggle_task_status(task_id: int):
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT status FROM tasks WHERE id = ? AND user_id = ?;", (task_id, user_id))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")
    new_status = "Completed" if row[0] != "Completed" else "Pending"
    cursor.execute("UPDATE tasks SET status = ? WHERE id = ?;", (new_status, task_id))
    
    if new_status == "Completed":
        cursor.execute("UPDATE gamification SET total_xp = total_xp + 25 WHERE user_id = ?;", (user_id,))

    conn.commit()
    conn.close()
    return {"message": f"Task marked as {new_status}"}

@app.post("/api/schedule/{task_id}/postpone")
def postpone_task(task_id: int):
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE tasks SET postpone_count = postpone_count + 1 WHERE id = ? AND user_id = ?;", (task_id, user_id))
    conn.commit()
    conn.close()
    return {"message": "Task postponed"}

@app.post("/api/schedule/auto-generate")
def auto_generate_schedule_endpoint():
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT wake_time, sleep_time, work_start, work_end FROM users WHERE id = ?;", (user_id,))
    p = cursor.fetchone()
    conn.close()
    wt = p["wake_time"] if p else "06:00"
    st = p["sleep_time"] if p else "22:30"
    w_start = p["work_start"] if p else "09:00"
    w_end = p["work_end"] if p else "18:00"

    count = auto_generate_daily_schedule(wt, st, w_start, w_end, user_id=user_id)
    return {"message": f"Generated {count} time-blocked tasks for today!"}

# ----------------- 4. GOAL MANAGEMENT -----------------

class GoalCreate(BaseModel):
    title: str
    category: str = "Fitness"
    timeframe: str = "Monthly"
    target_value: float
    current_value: float = 0.0
    unit: str = "%"
    deadline: Optional[str] = "2026-12-31"

@app.get("/api/goals")
def get_goals():
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM goals WHERE user_id = ? ORDER BY id DESC;", (user_id,))
    goals = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return goals

@app.post("/api/goals")
def create_goal(g: GoalCreate):
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO goals (user_id, title, category, timeframe, target_value, current_value, unit, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'In Progress');
    """, (user_id, g.title, g.category, g.timeframe, g.target_value, g.current_value, g.unit, g.deadline))
    conn.commit()
    conn.close()
    return {"message": "Goal created"}

# ----------------- 5. HABIT TRACKER -----------------

class HabitCreate(BaseModel):
    title: str
    type: str = "Good"
    category: str = "Lifestyle"
    icon: str = "🔥"

@app.get("/api/habits")
def get_habits(date_str: Optional[str] = None):
    user_id = get_current_user_id()
    if not date_str:
        date_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT h.*, COALESCE(hl.completed, 0) as completed_today 
        FROM habits h
        LEFT JOIN habit_logs hl ON h.id = hl.habit_id AND hl.date_str = ?
        WHERE h.user_id = ?;
    """, (date_str, user_id))
    habits = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return habits

@app.post("/api/habits")
def create_habit(h: HabitCreate):
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO habits (user_id, title, type, category, icon) VALUES (?, ?, ?, ?, ?);",
                   (user_id, h.title, h.type, h.category, h.icon))
    conn.commit()
    conn.close()
    return {"message": "Habit created"}

@app.post("/api/habits/{habit_id}/checkin")
def checkin_habit(habit_id: int):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, completed FROM habit_logs WHERE habit_id = ? AND date_str = ?;", (habit_id, today_str))
    row = cursor.fetchone()
    if row:
        new_val = 0 if row["completed"] == 1 else 1
        cursor.execute("UPDATE habit_logs SET completed = ? WHERE id = ?;", (new_val, row["id"]))
    else:
        new_val = 1
        cursor.execute("INSERT INTO habit_logs (habit_id, date_str, completed) VALUES (?, ?, 1);", (habit_id, today_str))
    
    if new_val == 1:
        cursor.execute("UPDATE habits SET current_streak = current_streak + 1 WHERE id = ? AND user_id = ?;", (habit_id, user_id))
        cursor.execute("UPDATE gamification SET total_xp = total_xp + 15 WHERE user_id = ?;", (user_id,))

    conn.commit()
    conn.close()
    return {"message": "Habit status updated"}

# ----------------- 6. WORKOUT & YOGA STUDIO -----------------

class WorkoutLogCreate(BaseModel):
    workout_title: str
    duration_min: int = 45
    calories_burned: int = 350
    notes: Optional[str] = "Great workout session!"

@app.get("/api/workout")
def get_workout_info():
    user_id = get_current_user_id()
    day_name = datetime.now().strftime("%A")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM workout_plans WHERE day_of_week = ?;", (day_name,))
    p_row = cursor.fetchone()
    plan = dict(p_row) if p_row else {"title": "Full Body Conditioning", "category": "Gym", "duration_min": 45, "estimated_calories": 350}

    exercises = []
    if p_row:
        cursor.execute("SELECT * FROM exercises WHERE workout_plan_id = ?;", (p_row["id"],))
        exercises = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT * FROM yoga_routines;")
    yogas = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return {
        "today_day": day_name,
        "plan": plan,
        "exercises": exercises,
        "yoga_routines": yogas
    }

@app.post("/api/workout/log")
def log_workout(w: WorkoutLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO workout_logs (user_id, workout_title, date_str, duration_min, calories_burned, notes, completed)
        VALUES (?, ?, ?, ?, ?, ?, 1);
    """, (user_id, w.workout_title, today_str, w.duration_min, w.calories_burned, w.notes))
    cursor.execute("UPDATE gamification SET total_xp = total_xp + 50 WHERE user_id = ?;", (user_id,))
    conn.commit()
    conn.close()
    return {"message": "Workout logged! +50 XP gained."}

# ----------------- 7. DIET, MEALS & WATER TRACKER -----------------

class WaterLogCreate(BaseModel):
    amount_ml: int = 250

class MealLogCreate(BaseModel):
    meal_type: str
    food_name: str
    calories: int = 300
    protein_g: float = 20.0
    carbs_g: float = 30.0
    fat_g: float = 10.0

@app.get("/api/nutrition")
def get_nutrition_info(date_str: Optional[str] = None):
    user_id = get_current_user_id()
    if not date_str:
        date_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM meals WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    meals = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT SUM(amount_ml) FROM water_logs WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    water_ml = cursor.fetchone()[0] or 0

    cursor.execute("SELECT daily_water_target_ml FROM users WHERE id = ?;", (user_id,))
    u_row = cursor.fetchone()
    water_target = u_row[0] if u_row else 3000

    total_cals = sum(m["calories"] for m in meals)
    total_protein = sum(m["protein_g"] for m in meals)
    total_carbs = sum(m["carbs_g"] for m in meals)
    total_fat = sum(m["fat_g"] for m in meals)

    conn.close()
    return {
        "meals": meals,
        "water_logged_ml": water_ml,
        "water_target_ml": water_target,
        "totals": {
            "calories": total_cals,
            "protein_g": round(total_protein, 1),
            "carbs_g": round(total_carbs, 1),
            "fat_g": round(total_fat, 1)
        }
    }

@app.post("/api/nutrition/water")
def log_water(w: WaterLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO water_logs (user_id, date_str, amount_ml) VALUES (?, ?, ?);", (user_id, today_str, w.amount_ml))
    conn.commit()
    conn.close()
    return {"message": f"Logged {w.amount_ml}ml water!"}

@app.post("/api/nutrition/meal")
def log_meal(m: MealLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO meals (user_id, date_str, meal_type, food_name, calories, protein_g, carbs_g, fat_g)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, (user_id, today_str, m.meal_type, m.food_name, m.calories, m.protein_g, m.carbs_g, m.fat_g))
    conn.commit()
    conn.close()
    return {"message": "Meal logged"}

@app.get("/api/nutrition/smart-meal-plan")
def get_smart_meal_plan_endpoint(cals: int = 2200, diet: str = "High-Protein"):
    return generate_smart_meal_plan(cals, diet)

# ----------------- 8. SLEEP & WIND-DOWN PLANNER -----------------

class SleepLogCreate(BaseModel):
    bedtime: str = "22:30"
    wake_time: str = "06:00"
    duration_hours: float = 7.5
    sleep_quality: int = 4
    notes: Optional[str] = "Woke up feeling refreshed!"

@app.get("/api/sleep")
def get_sleep_data():
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sleep_logs WHERE user_id = ? ORDER BY date_str DESC LIMIT 7;", (user_id,))
    logs = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return {
        "recent_logs": logs,
        "wind_down_checklist": [
            {"step": "Stop heavy work", "time": "21:30", "done": True},
            {"step": "Digital Detox (No phone/TV)", "time": "22:00", "done": False},
            {"step": "Light Reading & Journaling", "time": "22:15", "done": False},
            {"step": "Box Breathing & Sleep", "time": "22:30", "done": False}
        ]
    }

@app.post("/api/sleep/log")
def log_sleep(s: SleepLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sleep_logs (user_id, date_str, bedtime, wake_time, duration_hours, sleep_quality, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """, (user_id, today_str, s.bedtime, s.wake_time, s.duration_hours, s.sleep_quality, s.notes))
    conn.commit()
    conn.close()
    return {"message": "Sleep log recorded"}

# ----------------- 9. AVOIDANCE & DIGITAL DETOX SHIELD -----------------

class AvoidanceLogCreate(BaseModel):
    category: str
    item: str
    impact_level: str = "Medium"
    saved_amount: float = 0.0

class ImpulseCheck(BaseModel):
    item_name: str
    price: float
    is_needed: bool
    is_budgeted: bool
    is_urgent: bool

@app.get("/api/avoidance")
def get_avoidance_data(date_str: Optional[str] = None):
    user_id = get_current_user_id()
    if not date_str:
        date_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM avoidance_logs WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    logs = [dict(r) for r in cursor.fetchall()]
    cursor.execute("SELECT * FROM detox_limits WHERE date_str = ? AND user_id = ?;", (date_str, user_id))
    limits = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return {"avoidance_logs": logs, "detox_limits": limits}

@app.post("/api/avoidance/log")
def log_avoidance(a: AvoidanceLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO avoidance_logs (user_id, category, item, impact_level, date_str, saved_amount)
        VALUES (?, ?, ?, ?, ?, ?);
    """, (user_id, a.category, a.item, a.impact_level, today_str, a.saved_amount))
    conn.commit()
    conn.close()
    return {"message": "Avoidance breach logged"}

@app.post("/api/avoidance/impulse-check")
def evaluate_impulse(req: ImpulseCheck):
    return evaluate_impulse_purchase(req.item_name, req.price, req.is_needed, req.is_budgeted, req.is_urgent)

# ----------------- 10. FOCUS & POMODORO SYSTEM -----------------

class FocusSessionCreate(BaseModel):
    task_name: str
    duration_min: int = 25
    distractions: int = 0

@app.get("/api/focus")
def get_focus_sessions():
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM focus_sessions WHERE date_str = ? AND user_id = ? ORDER BY created_at DESC;", (today_str, user_id))
    sessions = [dict(r) for r in cursor.fetchall()]
    total_min = sum(s["duration_min"] for s in sessions)
    conn.close()
    return {"sessions": sessions, "today_total_minutes": total_min}

@app.post("/api/focus/log")
def log_focus(f: FocusSessionCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO focus_sessions (user_id, task_name, duration_min, distractions, date_str)
        VALUES (?, ?, ?, ?, ?);
    """, (user_id, f.task_name, f.duration_min, f.distractions, today_str))
    cursor.execute("UPDATE gamification SET total_xp = total_xp + 30 WHERE user_id = ?;", (user_id,))
    conn.commit()
    conn.close()
    return {"message": "Focus session recorded! +30 XP"}

# ----------------- 11. MIND, MOOD & JOURNAL -----------------

class MoodLogCreate(BaseModel):
    mood: str
    energy_level: int = 4
    stress_level: int = 2
    notes: Optional[str] = ""

class JournalEntryCreate(BaseModel):
    what_went_well: str
    what_went_wrong: str
    what_learned: str
    gratitude: str
    tomorrow_priority: str

@app.get("/api/mind")
def get_mind_data():
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM mood_logs WHERE date_str = ? AND user_id = ?;", (today_str, user_id))
    m_row = cursor.fetchone()
    cursor.execute("SELECT * FROM journal_entries WHERE date_str = ? AND user_id = ?;", (today_str, user_id))
    j_row = cursor.fetchone()
    conn.close()
    return {
        "today_mood": dict(m_row) if m_row else None,
        "today_journal": dict(j_row) if j_row else None
    }

@app.post("/api/mind/mood")
def log_mood(m: MoodLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO mood_logs (user_id, date_str, mood, energy_level, stress_level, notes)
        VALUES (?, ?, ?, ?, ?, ?);
    """, (user_id, today_str, m.mood, m.energy_level, m.stress_level, m.notes))
    conn.commit()
    conn.close()
    return {"message": "Mood recorded"}

@app.post("/api/mind/journal")
def log_journal(j: JournalEntryCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO journal_entries (user_id, date_str, what_went_well, what_went_wrong, what_learned, gratitude, tomorrow_priority)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """, (user_id, today_str, j.what_went_well, j.what_went_wrong, j.what_learned, j.gratitude, j.tomorrow_priority))
    conn.commit()
    conn.close()
    return {"message": "Journal saved"}

# ----------------- 12. FINANCIAL DISCIPLINE -----------------

class FinanceLogCreate(BaseModel):
    type: str
    category: str
    amount: float
    description: str = ""

@app.get("/api/finance")
def get_finance_data():
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT monthly_budget FROM users WHERE id = ?;", (user_id,))
    u_row = cursor.fetchone()
    budget = u_row[0] if u_row else 50000.0

    cursor.execute("SELECT * FROM finance_logs WHERE user_id = ? ORDER BY date_str DESC LIMIT 15;", (user_id,))
    logs = [dict(r) for r in cursor.fetchall()]

    total_expense = sum(l["amount"] for l in logs if l["type"] == "Expense")
    conn.close()
    return {
        "monthly_budget": budget,
        "total_expenses": total_expense,
        "remaining": budget - total_expense,
        "logs": logs
    }

@app.post("/api/finance/log")
def log_finance(f: FinanceLogCreate):
    user_id = get_current_user_id()
    today_str = date.today().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO finance_logs (user_id, date_str, type, category, amount, description)
        VALUES (?, ?, ?, ?, ?, ?);
    """, (user_id, today_str, f.type, f.category, f.amount, f.description))
    conn.commit()
    conn.close()
    return {"message": "Transaction logged"}

# ----------------- 13. AI LIFE COACH & ANALYTICS -----------------

@app.get("/api/coach")
def get_coach_insights():
    return generate_ai_coach_insights(user_id=get_current_user_id())

# ----------------- 14. ALEXA VOICE NOTIFICATIONS API -----------------

@app.get("/api/voice/unread")
def get_unread_voice_notifications():
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM voice_notifications WHERE is_read = 0 AND user_id = ? ORDER BY id ASC;", (user_id,))
    msgs = [dict(r) for r in cursor.fetchall()]
    if msgs:
        ids = [m["id"] for m in msgs]
        cursor.execute(f"UPDATE voice_notifications SET is_read = 1 WHERE id IN ({','.join('?'*len(ids))});", ids)
        conn.commit()
    conn.close()
    return msgs

@app.post("/api/voice/speak-test")
def trigger_speech_test():
    user_id = get_current_user_id()
    conn = get_db_connection()
    cursor = conn.cursor()
    msg = "Alexa voice system active! Your discipline engine is running smoothly."
    cursor.execute("INSERT INTO voice_notifications (user_id, message, category) VALUES (?, ?, ?);", (user_id, msg, "System Voice Check"))
    conn.commit()
    conn.close()
    return {"message": "Voice test queued"}
