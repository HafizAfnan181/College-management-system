import io
from datetime import date, timedelta
from flask import (Blueprint, render_template, request, redirect, url_for,
                    flash, send_file)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from db import query
from utils import save_photo, delete_photo, autofit_columns
from config import Config
from blueprints.auth import login_required

teachers_bp = Blueprint("teachers", __name__, url_prefix="/teachers")

RANKS = ["Senior Teacher", "Teacher", "Lab Assistant", "Instructor", "Workshop Assistant", "Other"]


@teachers_bp.route("/")
@login_required
def list_teachers():
    teachers = query("SELECT * FROM teachers ORDER BY name", fetchall=True)
    today = date.today().isoformat()
    att_today = {r["teacher_id"]: r["status"] for r in
                 query("SELECT teacher_id, status FROM attendance_teachers WHERE att_date=%s", (today,), fetchall=True)}
    for t in teachers:
        t["today_status"] = att_today.get(t["id"], "Not Marked")
    return render_template("teachers.html", teachers=teachers, ranks=RANKS, trades=Config.TRADES, today=today)


@teachers_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_teacher():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        contact_no = request.form.get("contact_no", "").strip()
        rank_title = request.form.get("rank_title", "").strip()
        trade = request.form.get("trade", "")

        if not name:
            flash("Teacher name is required.", "danger")
            return redirect(url_for("teachers.add_teacher"))

        photo_path = save_photo(request.files.get("photo"), "teachers")
        query(
            "INSERT INTO teachers (name, photo, contact_no, rank_title, trade) VALUES (%s,%s,%s,%s,%s)",
            (name, photo_path, contact_no, rank_title, trade), commit=True,
        )
        flash(f"Teacher '{name}' added.", "success")
        return redirect(url_for("teachers.list_teachers"))

    return render_template("teacher_form.html", ranks=RANKS, trades=Config.TRADES, teacher=None)


@teachers_bp.route("/edit/<int:teacher_id>", methods=["GET", "POST"])
@login_required
def edit_teacher(teacher_id):
    teacher = query("SELECT * FROM teachers WHERE id=%s", (teacher_id,), fetchone=True)
    if not teacher:
        flash("Teacher not found.", "danger")
        return redirect(url_for("teachers.list_teachers"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        contact_no = request.form.get("contact_no", "").strip()
        rank_title = request.form.get("rank_title", "").strip()
        trade = request.form.get("trade", "")

        photo_path = teacher["photo"]
        new_photo = save_photo(request.files.get("photo"), "teachers")
        if new_photo:
            delete_photo(photo_path)
            photo_path = new_photo

        query(
            "UPDATE teachers SET name=%s, photo=%s, contact_no=%s, rank_title=%s, trade=%s WHERE id=%s",
            (name, photo_path, contact_no, rank_title, trade, teacher_id), commit=True,
        )
        flash("Teacher details updated.", "success")
        return redirect(url_for("teachers.list_teachers"))

    return render_template("teacher_form.html", ranks=RANKS, trades=Config.TRADES, teacher=teacher)


@teachers_bp.route("/delete/<int:teacher_id>", methods=["POST"])
@login_required
def delete_teacher(teacher_id):
    teacher = query("SELECT * FROM teachers WHERE id=%s", (teacher_id,), fetchone=True)
    if teacher:
        delete_photo(teacher["photo"])
        query("DELETE FROM teachers WHERE id=%s", (teacher_id,), commit=True)
        flash(f"Teacher '{teacher['name']}' deleted.", "info")
    return redirect(url_for("teachers.list_teachers"))


@teachers_bp.route("/attendance/mark", methods=["POST"])
@login_required
def mark_attendance():
    att_date = request.form.get("date", date.today().isoformat())
    teacher_ids = request.form.getlist("teacher_id")
    for tid in teacher_ids:
        status = request.form.get(f"status_{tid}", "Absent")
        query(
            """INSERT INTO attendance_teachers (teacher_id, att_date, status) VALUES (%s,%s,%s)
               ON DUPLICATE KEY UPDATE status=VALUES(status)""",
            (tid, att_date, status), commit=True,
        )
    flash(f"Teacher attendance saved for {att_date}.", "success")
    return redirect(url_for("teachers.list_teachers"))


def _report_rows(period, teacher_id, the_date, month):
    params = []
    sql = """
        SELECT t.name, t.rank_title, t.trade, a.att_date, a.status
        FROM attendance_teachers a
        JOIN teachers t ON t.id = a.teacher_id
        WHERE 1=1
    """
    if period == "daily":
        sql += " AND a.att_date = %s"
        params.append(the_date)
    elif period == "weekly":
        end = date.fromisoformat(the_date)
        start = end - timedelta(days=6)
        sql += " AND a.att_date BETWEEN %s AND %s"
        params.extend([start.isoformat(), end.isoformat()])
    else:  # monthly
        sql += " AND DATE_FORMAT(a.att_date, '%%Y-%%m') = %s"
        params.append(month)

    if teacher_id:
        sql += " AND t.id = %s"
        params.append(teacher_id)
    sql += " ORDER BY a.att_date, t.name"
    return query(sql, params, fetchall=True)


@teachers_bp.route("/report")
@login_required
def report():
    period = request.args.get("period", "daily")
    teacher_id = request.args.get("teacher_id", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _report_rows(period, teacher_id, the_date, month)
    teachers = query("SELECT id, name FROM teachers ORDER BY name", fetchall=True)
    return render_template("teacher_report.html", rows=rows, teachers=teachers, period=period,
                            teacher_id=teacher_id, the_date=the_date, month=month)


@teachers_bp.route("/report/print")
@login_required
def report_print():
    period = request.args.get("period", "daily")
    teacher_id = request.args.get("teacher_id", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _report_rows(period, teacher_id, the_date, month)
    return render_template("teacher_report_print.html", rows=rows, period=period,
                            the_date=the_date, month=month, college=Config)


@teachers_bp.route("/report/export")
@login_required
def report_export():
    period = request.args.get("period", "daily")
    teacher_id = request.args.get("teacher_id", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _report_rows(period, teacher_id, the_date, month)

    wb = Workbook()
    ws = wb.active
    ws.title = "Teacher Attendance"
    header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.merge_cells("A1:E1")
    ws["A1"] = f"{Config.COLLEGE_NAME} - Teacher Attendance ({period.title()})"
    ws["A1"].font = Font(bold=True, size=13, color="2E7D32")
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.append([])
    headers = ["Name", "Rank", "Trade", "Date", "Status"]
    ws.append(headers)
    for cell in ws[3]:
        cell.fill = header_fill
        cell.font = header_font

    for r in rows:
        ws.append([r["name"], r["rank_title"], r["trade"], str(r["att_date"]), r["status"]])

    autofit_columns(ws, min_width=12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"teacher_attendance_{period}.xlsx",
                      mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
