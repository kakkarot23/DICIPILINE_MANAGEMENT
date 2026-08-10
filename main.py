"""
AURA Discipline & Lifestyle Operating System - Application Launcher
Automatically checks dependencies, initializes SQLite database, boots FastAPI server,
starts Alexa smart voice reminder engine, and launches browser UI.
"""

import sys
import subprocess
import os
import time
import webbrowser

# Ensure UTF-8 output encoding for Windows stdout
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def check_and_install_dependencies():
    """Ensure required packages are available."""
    required = ["fastapi", "uvicorn", "pydantic"]
    missing = []
    
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[AURA OS Setup]: Installing missing requirements ({', '.join(missing)})...")
        subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing)
        print("[AURA OS Setup]: Requirements installed successfully.")

def open_browser():
    """Launch user browser after short delay."""
    time.sleep(1.5)
    print("\n[AURA OS]: Opening Dashboard at http://localhost:8000/ ...\n")
    webbrowser.open("http://localhost:8000/")

if __name__ == "__main__":
    check_and_install_dependencies()

    import uvicorn
    from app import app

    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    print("=" * 60)
    print(" [AURA DISCIPLINE & LIFESTYLE OPERATING SYSTEM ACTIVATED]")
    print(" Server running at: http://127.0.0.1:8000")
    print(" Alexa Voice Reminder Engine: ENABLED")
    print("=" * 60)

    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
