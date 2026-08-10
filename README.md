# 🌱 AURA — Discipline & Lifestyle Operating System

> **A Complete AI-Powered Personal Discipline, Lifestyle, Scheduler, Workout, Diet, Avoidance, and Gamified Life Management Platform.**

---

## 🌟 Overview

**AURA Discipline OS** is a personal life-management system engineered with Python (FastAPI, SQLite, APScheduler, AI Engines), **SHA — A Female 2-Way AI Voice Assistant**, **My Life Tree Gamification System**, and a modern **Graphical Analytics Studio Dashboard**.

Unlike basic fitness apps, AURA manages your entire daily life cycle—from morning wake-up schedules, hydration, workouts, meal plans, deep-work Pomodoro sessions, impulse spending shield, sleep wind-down routines, to nightly reflections.

---

## 📸 Webpage Visual Showcase & Screenshots

### 1. 📊 Graphical Analytics & Performance Studio Dashboard
![Graphical Analytics Studio](screenshots/full_graphical_analytics_dashboard_1786335163524.png)

### 2. 🌱 My Life Tree Gamification & Seed 🌱 (0/NIL) Starting State
![Seed Starting State](screenshots/final_dashboard_view_1786331808530.png)

### 3. 🎙️ SHA — 2-Way Female AI Voice Assistant (Wake-Word Listening Mode)
![SHA Female Voice Assistant](screenshots/sha_listening_status_1786334180430.png)

### 4. 🔐 User Profile Registration Modal
![User Registration Modal](screenshots/registration_modal_view_1786331580560.png)

### 5. 🔐 User Login & Profile Modal
![Login Modal](screenshots/login_modal_view_1786331573466.png)

### 6. 📅 Smart Daily Scheduler & Calendar
![Scheduler Calendar](screenshots/scheduler_calendar_1786330605125.png)

### 7. 🎯 Goal Management Pyramid
![Goal Pyramid](screenshots/goal_pyramid_1786330613776.png)

### 8. 🔥 Habit Matrix Tracker
![Habit Tracker](screenshots/habit_tracker_1786330629953.png)

### 9. 🏋️ Workout & Yoga Studio
![Workout Studio](screenshots/workout_yoga_1786330642414.png)

### 10. 🥗 Diet, Nutrition & Water Tracker
![Diet & Water Tracker](screenshots/diet_water_1786330653357.png)

### 11. 😴 Sleep & Wind-Down Planner
![Sleep Planner](screenshots/sleep_planner_1786330666257.png)

### 12. 📵 Avoidance & Digital Detox Shield
![Avoidance & Detox Shield](screenshots/avoidance_detox_1786330681935.png)

### 13. ⏱️ Focus / Pomodoro Studio
![Focus Pomodoro Studio](screenshots/focus_pomodoro_1786330693912.png)

### 14. 🧠 Mind, Mood & Journaling
![Mind & Journal](screenshots/mind_journal_1786330701853.png)

### 15. 💰 Financial Discipline Tracker
![Financial Discipline](screenshots/financial_discipline_1786330710521.png)

### 16. 🤖 AI Personal Life Coach Insights
![AI Life Coach](screenshots/ai_life_coach_1786330723597.png)

---

## 🔥 Key Features & Capabilities

### 🌱 1. My Life Tree Gamification System
- **Real-Life Consistency = Virtual Tree Health**: Your daily real-life achievement completion directly nourishes your personal Life Tree.
- **Growth Stages**: `Seed 🌱` $\rightarrow$ `Sprout 🌱🌱` $\rightarrow$ `Young Plant 🌿` $\rightarrow$ `Growing Tree 🌳` $\rightarrow$ `Healthy Tree 🌳🌳` $\rightarrow$ `Legendary Tree 🌸`.
- **7 Mineral Pillars**: Strength, Learning, Energy, Vitality, Mind, Discipline.
- **Tri-State Achievement Checklist**:
  - `✅ Achieved` (+Water +XP +Mineral XP)
  - `🟡 Partial` (+Partial Water)
  - `❌ Missed` (Less nourishment)

### 🎙️ 2. SHA — 2-Way Female AI Voice Assistant
- **Female Voice Synthesis Engine**: Spoken responses in a clear, natural female tone (`Microsoft Zira`, `Google US English Female`, `Samantha`, pitch `1.15`).
- **Wake-Word Activation ("SHA")**: Hands-free 2-way microphone communication when you say **"SHA"**, **"HEY SHA"**, **"OK SHA"**, or **"HI SHA"**.
- **Voice Commands**:
  - *"SHA, what is my score?"*
  - *"SHA, log 500ml water"*
  - *"SHA, auto plan my day"*
  - *"SHA, start focus timer"*
  - *"SHA, log workout"*
  - *"SHA, open [habits / goals / diet / sleep / coach]"*

### 📊 3. Graphical Analytics & Performance Studio
- **7-Day Discipline & Task Trend (Line Chart)**: Dual line chart plotting your discipline score alongside your task completion rate.
- **Life Tree Minerals Balance (Radar Chart)**: Hexagonal spider radar chart showing your 6 Mineral Pillars.
- **Tri-State Achievement Breakdown (Bar Chart)**: Visualizing Achieved ✅, Partial 🟡, and Missed ❌ counts.
- **Discipline Score Weights (Doughnut Chart)**: Ring chart displaying category weight distribution.

### 🔐 4. Multi-User Authentication & Profile Management
- Custom registration with target wake times, sleep schedules, daily water goals, and monthly budget limits.
- Fresh user accounts start at **Seed 🌱** state with **0 / NIL** data.

---

## 🛠️ Technology Stack

- **Backend Framework**: Python `FastAPI`, `Uvicorn`
- **Database**: SQLite (`discipline_system.db`)
- **Background Engine**: Daemon Threading (`reminder_engine.py`)
- **Voice Synthesis & Recognition**: Web Speech API (`SpeechSynthesis` + `SpeechRecognition`)
- **Frontend UI**: Vanilla JavaScript (ES6+), HTML5, CSS3 Glassmorphism, Chart.js, Lucide Icons

---

## 🚀 Quick Start & Installation

### Prerequisites
- Python 3.9 or higher

### Installation

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/kakkarot23/DICIPILINE_MANAGEMENT.git
   cd DICIPILINE_MANAGEMENT
   ```

2. **Install Python Dependencies**:
   ```bash
   pip install fastapi uvicorn pydantic
   ```

3. **Start the Application**:
   - Double-click **`Start_App.bat`** in the project folder or **`Start AURA Discipline OS.bat`** on your Desktop.
   - Or run manually:
     ```bash
     python main.py
     ```

4. **Access the Application**:
   Open your browser to [http://localhost:8000/](http://localhost:8000/)

---

## 🖥️ Desktop Shortcut Launcher

A ready-to-run batch file is included:
- `Start_App.bat` (Workspace Launcher)
- `Start AURA Discipline OS.bat` (Desktop Shortcut)

Double-clicking automatically starts the server process, initializes the SHA Voice Engine, and opens the dashboard UI instantly.

---

## 📄 License
MIT License. Built for discipline, consistency, and daily excellence.
