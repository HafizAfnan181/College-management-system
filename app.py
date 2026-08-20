import os
from datetime import datetime
from flask import Flask, session, render_template
from config import Config
from db import init_database

from blueprints.auth import auth_bp
from blueprints.dashboard import dashboard_bp
from blueprints.students import students_bp
from blueprints.attendance import attendance_bp
from blueprints.fees import fees_bp
from blueprints.teachers import teachers_bp
from blueprints.staff import staff_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.secret_key = Config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(fees_bp)
    app.register_blueprint(teachers_bp)
    app.register_blueprint(staff_bp)

    @app.context_processor
    def inject_globals():
        return {
            "college_name": Config.COLLEGE_NAME,
            "college_full_name": Config.COLLEGE_FULL_NAME,
            "current_year": datetime.now().year,
            "logged_in_admin": session.get("admin_username"),
        }

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        return "File too large. Maximum upload size is 8 MB.", 413

    return app


app = create_app()

if __name__ == "__main__":
    # Initialize DB (creates database/tables + default admin if missing)
    try:
        init_database()
    except Exception as exc:
        print("=" * 70)
        print("[WARNING] Could not initialize the database automatically.")
        print(f"Reason: {exc}")
        print("Make sure MySQL (XAMPP) is running, then either:")
        print("  1) Import database/schema.sql manually via phpMyAdmin, or")
        print("  2) Fix your MySQL credentials in config.py / .env and restart.")
        print("=" * 70)

    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
