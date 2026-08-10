"""
Database Layer for Discipline & Lifestyle Operating System
Uses Python's built-in sqlite3 database for local, zero-friction storage.
Supports User Authentication, Personal Profiles, and Fresh Seed 🌱 0/NIL State.
"""

import sqlite3
import os
import json
import hashlib
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "discipline_system.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        name TEXT NOT NULL,
        wake_time TEXT DEFAULT '06:00',
        sleep_time TEXT DEFAULT '22:30',
        work_start TEXT DEFAULT '09:00',
        work_end TEXT DEFAULT '18:00',
        daily_water_target_ml INTEGER DEFAULT 3000,
        daily_focus_target_min INTEGER DEFAULT 180,
        daily_step_target INTEGER DEFAULT 8000,
        monthly_budget REAL DEFAULT 50000.0,
        voice_notifications_enabled INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Active Session Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS active_session (
        id INTEGER PRIMARY KEY DEFAULT 1,
        user_id INTEGER,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # Schedule / Tasks
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        title TEXT NOT NULL,
        category TEXT DEFAULT 'Personal',
        start_time TEXT,
        end_time TEXT,
        duration_min INTEGER DEFAULT 30,
        priority TEXT DEFAULT 'Medium',
        location TEXT,
        notes TEXT,
        repeat_schedule TEXT DEFAULT 'None',
        status TEXT DEFAULT 'Pending',
        postpone_count INTEGER DEFAULT 0,
        date_str TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Goals
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        title TEXT NOT NULL,
        category TEXT DEFAULT 'Fitness',
        timeframe TEXT DEFAULT 'Monthly',
        target_value REAL,
        current_value REAL DEFAULT 0,
        unit TEXT,
        parent_id INTEGER DEFAULT NULL,
        deadline TEXT,
        status TEXT DEFAULT 'In Progress',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Habits
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        title TEXT NOT NULL,
        type TEXT DEFAULT 'Good',
        category TEXT DEFAULT 'Lifestyle',
        frequency TEXT DEFAULT 'Daily',
        target_per_day INTEGER DEFAULT 1,
        current_streak INTEGER DEFAULT 0,
        best_streak INTEGER DEFAULT 0,
        icon TEXT DEFAULT '🔥',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS habit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        habit_id INTEGER NOT NULL,
        date_str TEXT NOT NULL,
        completed INTEGER DEFAULT 1,
        notes TEXT,
        FOREIGN KEY (habit_id) REFERENCES habits(id)
    );
    """)

    # Avoidance Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS avoidance_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        category TEXT NOT NULL,
        item TEXT NOT NULL,
        impact_level TEXT DEFAULT 'Medium',
        date_str TEXT NOT NULL,
        saved_amount REAL DEFAULT 0.0,
        notes TEXT
    );
    """)

    # Digital Detox App Limits
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS detox_limits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        app_name TEXT NOT NULL,
        limit_minutes INTEGER NOT NULL,
        used_minutes INTEGER DEFAULT 0,
        date_str TEXT NOT NULL
    );
    """)

    # Workouts & Exercises
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workout_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        day_of_week TEXT NOT NULL,
        title TEXT NOT NULL,
        category TEXT DEFAULT 'Gym',
        duration_min INTEGER DEFAULT 45,
        estimated_calories INTEGER DEFAULT 300
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exercises (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workout_plan_id INTEGER,
        name TEXT NOT NULL,
        target_muscle TEXT,
        sets INTEGER DEFAULT 3,
        reps INTEGER DEFAULT 10,
        weight_kg REAL DEFAULT 0,
        rest_sec INTEGER DEFAULT 60,
        instructions TEXT,
        FOREIGN KEY (workout_plan_id) REFERENCES workout_plans(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workout_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        workout_title TEXT NOT NULL,
        date_str TEXT NOT NULL,
        duration_min INTEGER,
        calories_burned INTEGER,
        notes TEXT,
        completed INTEGER DEFAULT 1
    );
    """)

    # Yoga Poses DB
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS yoga_routines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT DEFAULT 'Stretching',
        duration_min INTEGER DEFAULT 15,
        difficulty TEXT DEFAULT 'Beginner',
        benefits TEXT,
        instructions TEXT
    );
    """)

    # Diet & Meals & Water
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS meals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        meal_type TEXT NOT NULL,
        food_name TEXT NOT NULL,
        calories INTEGER DEFAULT 0,
        protein_g REAL DEFAULT 0,
        carbs_g REAL DEFAULT 0,
        fat_g REAL DEFAULT 0,
        is_healthy INTEGER DEFAULT 1
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS water_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        amount_ml INTEGER NOT NULL,
        logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Sleep Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sleep_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        bedtime TEXT,
        wake_time TEXT,
        duration_hours REAL,
        sleep_quality INTEGER,
        screen_free_before_bed INTEGER DEFAULT 1,
        notes TEXT
    );
    """)

    # Focus Sessions (Pomodoro)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS focus_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        task_name TEXT NOT NULL,
        duration_min INTEGER NOT NULL,
        distractions INTEGER DEFAULT 0,
        date_str TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Mood & Journal
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mood_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        mood TEXT NOT NULL,
        energy_level INTEGER DEFAULT 3,
        stress_level INTEGER DEFAULT 2,
        notes TEXT
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS journal_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        what_went_well TEXT,
        what_went_wrong TEXT,
        what_learned TEXT,
        gratitude TEXT,
        tomorrow_priority TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Finance Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS finance_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        type TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        description TEXT
    );
    """)

    # Gamification
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gamification (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        total_xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 1,
        discipline_streak INTEGER DEFAULT 0,
        unlocked_badges TEXT DEFAULT '[]',
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # Life Tree Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS life_tree (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        tree_name TEXT DEFAULT 'Personal Life Tree',
        tree_type TEXT DEFAULT 'Life Tree',
        stage TEXT DEFAULT 'Seed',
        stage_level INTEGER DEFAULT 1,
        health_pct REAL DEFAULT 100.0,
        water_earned INTEGER DEFAULT 0,
        water_target INTEGER DEFAULT 100,
        total_growth_points REAL DEFAULT 0.0,
        streak_multiplier REAL DEFAULT 1.0,
        minerals_json TEXT DEFAULT '{"strength": 50, "learning": 50, "energy": 50, "vitality": 50, "mind": 50, "discipline": 50}',
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        mineral TEXT DEFAULT 'vitality',
        water_reward INTEGER DEFAULT 10,
        mineral_reward INTEGER DEFAULT 5,
        category TEXT DEFAULT 'Personal'
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS achievement_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        achievement_id INTEGER NOT NULL,
        date_str TEXT NOT NULL,
        status TEXT DEFAULT 'none',
        note TEXT DEFAULT '',
        FOREIGN KEY (achievement_id) REFERENCES daily_achievements(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS life_tree_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        date_str TEXT NOT NULL,
        health_pct REAL,
        water_earned INTEGER,
        stage TEXT,
        notes TEXT
    );
    """)

    # Voice Announcements
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS voice_notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER DEFAULT 1,
        message TEXT NOT NULL,
        category TEXT DEFAULT 'Schedule',
        is_read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()
    conn.close()

def create_user_profile(username, password, name, wake_time="06:00", sleep_time="22:30", water_target=3000, budget=50000.0):
    """
    Registers a new user and initializes clean, fresh 0/NIL state starting with a SEED 🌱.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    pass_hash = hash_password(password)

    cursor.execute("""
        INSERT INTO users (username, password_hash, name, wake_time, sleep_time, daily_water_target_ml, monthly_budget)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """, (username, pass_hash, name, wake_time, sleep_time, water_target, budget))
    user_id = cursor.lastrowid

    # Initialize Fresh 0 / NIL Gamification
    cursor.execute("""
        INSERT INTO gamification (user_id, total_xp, level, discipline_streak, unlocked_badges)
        VALUES (?, 0, 1, 0, '[]');
    """, (user_id,))

    # Initialize Fresh SEED 🌱 Life Tree
    cursor.execute("""
        INSERT INTO life_tree (user_id, tree_name, tree_type, stage, stage_level, health_pct, water_earned, water_target, total_growth_points, streak_multiplier, minerals_json)
        VALUES (?, 'Personal Life Tree', 'Life Tree', 'Seed', 1, 100.0, 0, 100, 0.0, 1.0, '{"strength": 50, "learning": 50, "energy": 50, "vitality": 50, "mind": 50, "discipline": 50}');
    """, (user_id,))

    # Set as active session
    cursor.execute("INSERT OR REPLACE INTO active_session (id, user_id) VALUES (1, ?);", (user_id,))

    # Initialize Default Daily Achievements if missing
    cursor.execute("SELECT COUNT(*) FROM daily_achievements;")
    if cursor.fetchone()[0] == 0:
        achievements = [
            ("Wake up on time (by 6:00 AM)", "energy", 10, 8, "Sleep"),
            ("Drink 3L daily water target", "vitality", 12, 10, "Health"),
            ("Morning Exercise / Gym Workout", "strength", 15, 12, "Workout"),
            ("Healthy Macro-Balanced Meals", "energy", 10, 8, "Nutrition"),
            ("Read 20 minutes of personal growth book", "learning", 10, 10, "Study"),
            ("Deep Focus Work / Skill Study (2+ hrs)", "learning", 12, 10, "Work"),
            ("Walk 5,000+ steps outdoor", "strength", 8, 6, "Fitness"),
            ("Digital Detox & Screen-free wind-down", "personal", 12, 10, "Personal"),
            ("Sleep on time (by 10:30 PM)", "discipline", 15, 12, "Sleep")
        ]
        cursor.executemany("""
            INSERT INTO daily_achievements (title, mineral, water_reward, mineral_reward, category)
            VALUES (?, ?, ?, ?, ?);
        """, achievements)

    conn.commit()
    conn.close()
    return user_id

def seed_sample_data():
    """Ensure baseline setup and default user if database is empty."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users;")
    if cursor.fetchone()[0] == 0:
        # Create initial default user starting clean from SEED 🌱
        create_user_profile("jay", "admin123", "Jay", "06:00", "22:30", 3000, 50000.0)

    # Ensure active session exists
    cursor.execute("SELECT COUNT(*) FROM active_session;")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO active_session (id, user_id) VALUES (1, 1);")

    conn.commit()
    conn.close()

def get_current_user_id():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM active_session WHERE id = 1;")
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 1
