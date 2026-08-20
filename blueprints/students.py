from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import query
from utils import save_photo, delete_photo, add_years
from config import Config
from blueprints.auth import login_required

students_bp = Blueprint("students", __name__, url_prefix="/students")


def _create_fee_rows(student_id, admission_date, duration_years):
    """Create yearly fee rows for a newly admitted student."""
    for year_no in range(1, duration_years + 1):
        due = admission_date if year_no == 1 else add_years(admission_date, year_no - 1)
        query(
            "INSERT INTO fees (student_id, year_number, due_date, paid, amount) "
            "VALUES (%s, %s, %s, 0, 0) "
            "ON DUPLICATE KEY UPDATE due_date = VALUES(due_date)",
            (student_id, year_no, due),
            commit=True,
        )


@students_bp.route("/")
@login_required
def list_students():
    trade_filter = request.args.get("trade", "")
    shift_filter = request.args.get("shift", "")
    search = request.args.get("q", "").strip()

    sql = "SELECT * FROM students WHERE 1=1"
    params = []
    if trade_filter:
        sql += " AND trade = %s"
        params.append(trade_filter)
    if shift_filter:
        sql += " AND shift = %s"
        params.append(shift_filter)
    if search:
        sql += " AND (name LIKE %s OR roll_no LIKE %s OR cnic LIKE %s OR father_name LIKE %s)"
        like = f"%{search}%"
        params.extend([like, like, like, like])
    sql += " ORDER BY id DESC"

    students = query(sql, params, fetchall=True)
    return render_template(
        "students.html",
        students=students,
        trades=Config.TRADES,
        trade_filter=trade_filter,
        shift_filter=shift_filter,
        search=search,
    )


@students_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        father_name = request.form.get("father_name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        cnic = request.form.get("cnic", "").strip()
        dob = request.form.get("dob") or None
        phone = request.form.get("phone", "").strip()
        father_contact = request.form.get("father_contact", "").strip()
        admission_date = request.form.get("admission_date") or date.today().isoformat()
        trade = request.form.get("trade")
        shift = request.form.get("shift")
        address = request.form.get("address", "").strip()

        if not (name and father_name and roll_no and trade and shift):
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("students.add_student"))

        existing = query("SELECT id FROM students WHERE roll_no = %s", (roll_no,), fetchone=True)
        if existing:
            flash("A student with this Roll No already exists.", "danger")
            return redirect(url_for("students.add_student"))

        photo_path = save_photo(request.files.get("photo"), "students")
        duration_years = Config.SHIFT_DURATION.get(shift, 2)

        new_id = query(
            """INSERT INTO students
               (name, father_name, roll_no, cnic, dob, phone, father_contact, photo,
                admission_date, trade, shift, address, duration_years)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (name, father_name, roll_no, cnic, dob, phone, father_contact, photo_path,
             admission_date, trade, shift, address, duration_years),
            commit=True,
        )

        admission_dt = datetime.strptime(admission_date, "%Y-%m-%d").date()
        _create_fee_rows(new_id, admission_dt, duration_years)

        flash(f"Student '{name}' added successfully.", "success")
        return redirect(url_for("students.list_students"))

    return render_template("student_form.html", trades=Config.TRADES, student=None)


@students_bp.route("/edit/<int:student_id>", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    student = query("SELECT * FROM students WHERE id = %s", (student_id,), fetchone=True)
    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("students.list_students"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        father_name = request.form.get("father_name", "").strip()
        cnic = request.form.get("cnic", "").strip()
        dob = request.form.get("dob") or None
        phone = request.form.get("phone", "").strip()
        father_contact = request.form.get("father_contact", "").strip()
        trade = request.form.get("trade")
        shift = request.form.get("shift")
        address = request.form.get("address", "").strip()
        status = request.form.get("status", "Active")

        photo_path = student["photo"]
        new_photo = save_photo(request.files.get("photo"), "students")
        if new_photo:
            delete_photo(photo_path)
            photo_path = new_photo

        query(
            """UPDATE students SET name=%s, father_name=%s, cnic=%s, dob=%s, phone=%s,
               father_contact=%s, photo=%s, trade=%s, shift=%s, address=%s, status=%s
               WHERE id=%s""",
            (name, father_name, cnic, dob, phone, father_contact, photo_path,
             trade, shift, address, status, student_id),
            commit=True,
        )
        flash("Student details updated.", "success")
        return redirect(url_for("students.list_students"))

    return render_template("student_form.html", trades=Config.TRADES, student=student)


@students_bp.route("/delete/<int:student_id>", methods=["POST"])
@login_required
def delete_student(student_id):
    student = query("SELECT * FROM students WHERE id = %s", (student_id,), fetchone=True)
    if student:
        delete_photo(student["photo"])
        query("DELETE FROM students WHERE id = %s", (student_id,), commit=True)
        flash(f"Student '{student['name']}' deleted.", "info")
    return redirect(url_for("students.list_students"))


@students_bp.route("/print/<int:student_id>")
@login_required
def print_student(student_id):
    student = query("SELECT * FROM students WHERE id = %s", (student_id,), fetchone=True)
    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("students.list_students"))
    return render_template("student_print.html", student=student, college=Config)


@students_bp.route("/print-all")
@login_required
def print_all_students():
    trade_filter = request.args.get("trade", "")
    shift_filter = request.args.get("shift", "")
    sql = "SELECT * FROM students WHERE 1=1"
    params = []
    if trade_filter:
        sql += " AND trade = %s"
        params.append(trade_filter)
    if shift_filter:
        sql += " AND shift = %s"
        params.append(shift_filter)
    sql += " ORDER BY trade, shift, name"
    students = query(sql, params, fetchall=True)
    return render_template("student_print_list.html", students=students, college=Config,
                            trade_filter=trade_filter, shift_filter=shift_filter)
