import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    # ---- Flask ----
    SECRET_KEY = os.environ.get("SECRET_KEY", "gtti-47nb-sgd-secret-key-change-me")

    # ---- MySQL (XAMPP defaults: host=localhost, user=root, password="") ----
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "gtti_47nb_sgd")

    # ---- Uploads ----
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "gif"}
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB

    # ---- Backups ----
    BACKUP_FOLDER = os.path.join(BASE_DIR, "backups")

    # ---- Default admin (created automatically on first run) ----
    DEFAULT_ADMIN_USERNAME = "gtti_admin"
    DEFAULT_ADMIN_PASSWORD = "gtti@attendance2026"

    # ---- College info ----
    COLLEGE_NAME = "GTTI 47NB SGD"
    COLLEGE_FULL_NAME = "Government Technical Training Institute, 47/NB, Sargodha"
    TRADES = [
        "Electronics Application",
        "Electrician",
        "Welding",
        "HVACR",
        "Mechanical Draftsman",
        "Civil Draftsman",
    ]
    SHIFT_DURATION = {"Morning": 2, "Evening": 1}  # years
