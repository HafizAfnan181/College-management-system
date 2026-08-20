"""
Desktop / .exe entry point for the GTTI 47NB SGD system.

This script runs the Flask app using a production-ready server (waitress)
and automatically opens it in the user's default web browser - giving a
"desktop app" feel while still being a normal Flask+MySQL web app
underneath (so it keeps working the same way after you package it with
PyInstaller).

Requirements before running / building the .exe:
  1. XAMPP must be installed and its MySQL service must be RUNNING.
  2. Run `pip install -r requirements.txt` once (or use the PyInstaller
     build which bundles everything).

To build the .exe (on Windows, inside this folder):
     pip install pyinstaller
     pyinstaller --noconfirm --onefile --add-data "templates;templates" ^
         --add-data "static;static" --add-data "database;database" ^
         --name GTTI_47NB_SGD run_desktop.py

The resulting GTTI_47NB_SGD.exe (in the dist/ folder) can be double
clicked to start the system - it will open automatically in the browser
at http://127.0.0.1:5000
"""
import os
import sys
import threading
import time
import webbrowser

from waitress import serve

# Make sure imports work whether run as a script or a frozen .exe
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS  # PyInstaller temp extraction folder
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)

from app import app  # noqa: E402
from db import init_database  # noqa: E402

HOST = "127.0.0.1"
PORT = 5000


def open_browser():
    time.sleep(1.5)
    webbrowser.open(f"http://{HOST}:{PORT}/")


if __name__ == "__main__":
    print("=" * 60)
    print(" GTTI 47NB SGD - Starting local server...")
    print(" Make sure XAMPP MySQL is running before continuing.")
    print("=" * 60)

    try:
        init_database()
    except Exception as exc:
        print(f"[ERROR] Could not connect to MySQL: {exc}")
        print("Please start XAMPP's MySQL module and restart this program.")
        input("Press Enter to exit...")
        sys.exit(1)

    threading.Thread(target=open_browser, daemon=True).start()
    print(f" Server running at http://{HOST}:{PORT}/  (Press CTRL+C to stop)")
    serve(app, host=HOST, port=PORT)
