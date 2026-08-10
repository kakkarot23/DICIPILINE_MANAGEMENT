"""
Smart Reminder Engine & SHA AI Female Voice Notification Daemon
Runs in a background thread to check upcoming tasks, water intake intervals,
wind-down routine triggers, and avoidance warnings.
Queues spoken audio messages into database for Sha Web Speech / Voice Synthesis output.
"""

import time
import threading
from datetime import datetime, date
from database import get_db_connection, get_current_user_id

class SmartReminderEngine:
    def __init__(self, interval_seconds=30):
        self.interval = interval_seconds
        self.running = False
        self.thread = None
        self.notified_task_ids = set()

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()

    def stop(self):
        self.running = False

    def _run_loop(self):
        while self.running:
            try:
                self.check_reminders()
            except Exception as e:
                print(f"[Reminder Engine Error]: {e}")
            time.sleep(self.interval)

    def check_reminders(self):
        now = datetime.now()
        current_time_str = now.strftime("%H:%M")
        today_str = date.today().isoformat()
        user_id = get_current_user_id()

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check user profile voice setting
        cursor.execute("SELECT voice_notifications_enabled FROM users WHERE id = ?;", (user_id,))
        p_row = cursor.fetchone()
        voice_enabled = p_row[0] if p_row else 1

        if not voice_enabled:
            conn.close()
            return

        # 1. Upcoming Tasks starting in next 15 minutes
        cursor.execute("""
            SELECT id, title, start_time, category FROM tasks 
            WHERE date_str = ? AND status = 'Pending' AND start_time IS NOT NULL AND user_id = ?;
        """, (today_str, user_id))
        
        pending_tasks = cursor.fetchall()
        for t in pending_tasks:
            t_id = t["id"]
            if t_id in self.notified_task_ids:
                continue
            
            st_str = t["start_time"]
            try:
                task_time = datetime.strptime(f"{today_str} {st_str}", "%Y-%m-%d %H:%M")
                diff_min = (task_time - now).total_seconds() / 60.0

                if 0 <= diff_min <= 15:
                    msg = f"🏋️ Your scheduled task '{t['title']}' starts in {int(diff_min)} minutes."
                    cursor.execute("INSERT INTO voice_notifications (user_id, message, category) VALUES (?, ?, ?);", (user_id, msg, t["category"]))
                    self.notified_task_ids.add(t_id)
            except ValueError:
                pass

        # 2. Hourly Water Hydration Check
        if now.minute == 0 and now.second < 30:
            cursor.execute("SELECT SUM(amount_ml) FROM water_logs WHERE date_str = ? AND user_id = ?;", (today_str, user_id))
            logged_water = cursor.fetchone()[0] or 0
            cursor.execute("SELECT daily_water_target_ml FROM users WHERE id = ?;", (user_id,))
            u_row = cursor.fetchone()
            target_water = u_row[0] if u_row else 3000

            if logged_water < target_water:
                msg = f"💧 Sha Hydration Alert: You have logged {logged_water}ml out of your {target_water}ml target. Drink a glass of water now!"
                cursor.execute("INSERT INTO voice_notifications (user_id, message, category) VALUES (?, ?, ?);", (user_id, msg, "Hydration"))

        # 3. Nightly Wind-Down Check at 21:30
        if current_time_str == "21:30" and now.second < 30:
            msg = "🌙 Sha Digital Detox Alert: It is 9:30 PM. Time to disconnect screens, stretch, and start your wind-down routine."
            cursor.execute("INSERT INTO voice_notifications (user_id, message, category) VALUES (?, ?, ?);", (user_id, msg, "Digital Detox"))

        conn.commit()
        conn.close()

reminder_engine = SmartReminderEngine()
