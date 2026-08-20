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

staff_bp = Blueprint("staff", __name__, url_prefix="/staff")

RANKS = ["Peon", "Sweeper", "Chowkidar (Security)", "Clerk", "Lab Attendant", "Driver", "Other"]


@staff_bp.route("/")
@login_required
def list_staff():
    staff_members = query("SELECT * FROM staff ORDER BY name", fetchall=True)
    today = date.today().isoformat()
    att_today = {r["staff_id"]: r["status"] for r in
                 query("SELECT staff_id, status FROM attendance_staff WHERE att_date=%s", (today,), fetchall=True)}
    for s in staff_members:
        s["today_status"] = att_today.get(s["id"], "Not Marked")
    return render_template("staff.html", staff_members=staff_members, ranks=RANKS, today=today)


@staff_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_staff():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        contact_no = request.form.get("contact_no", "").strip()
        rank_title = request.form.get("rank_title", "").strip()

        if not name:
            flash("Staff name is required.", "danger")
            return redirect(url_for("staff.add_staff"))

        photo_path = save_photo(request.files.get("photo"), "staff")
        query(
            "INSERT INTO staff (name, photo, contact_no, rank_title) VALUES (%s,%s,%s,%s)",
            (name, photo_path, contact_no, rank_title), commit=True,
        )
        flash(f"Staff member '{name}' added.", "success")
        return redirect(url_for("staff.list_staff"))

    return render_template("staff_form.html", ranks=RANKS, staff=None)


@staff_bp.route("/edit/<int:staff_id>", methods=["GET", "POST"])
@login_required
def edit_staff(staff_id):
    member = query("SELECT * FROM staff WHERE id=%s", (staff_id,), fetchone=True)
    if not member:
        flash("Staff member not found.", "danger")
        return redirect(url_for("staff.list_staff"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        contact_no = request.form.get("contact_no", "").strip()
        rank_title = request.form.get("rank_title", "").strip()

        photo_path = member["photo"]
        new_photo = save_photo(request.files.get("photo"), "staff")
        if new_photo:
            delete_photo(photo_path)
            photo_path = new_photo

        query(
            "UPDATE staff SET name=%s, photo=%s, contact_no=%s, rank_title=%s WHERE id=%s",
            (name, photo_path, contact_no, rank_title, staff_id), commit=True,
        )
        flash("Staff details updated.", "success")
        return redirect(url_for("staff.list_staff"))

    return render_template("staff_form.html", ranks=RANKS, staff=member)


@staff_bp.route("/delete/<int:staff_id>", methods=["POST"])
@login_required
def delete_staff(staff_id):
    member = query("SELECT * FROM staff WHERE id=%s", (staff_id,), fetchone=True)
    if member:
        delete_photo(member["photo"])
        query("DELETE FROM staff WHERE id=%s", (staff_id,), commit=True)
        flash(f"Staff member '{member['name']}' deleted.", "info")
    return redirect(url_for("staff.list_staff"))


@staff_bp.route("/attendance/mark", methods=["POST"])
@login_required
def mark_attendance():
    att_date = request.form.get("date", date.today().isoformat())
    staff_ids = request.form.getlist("staff_id")
    for sid in staff_ids:
        status = request.form.get(f"status_{sid}", "Absent")
        query(
            """INSERT INTO attendance_staff (staff_id, att_date, status) VALUES (%s,%s,%s)
               ON DUPLICATE KEY UPDATE status=VALUES(status)""",
            (sid, att_date, status), commit=True,
        )
    flash(f"Staff attendance saved for {att_date}.", "success")
    return redirect(url_for("staff.list_staff"))


def _report_rows(period, staff_id, the_date, month):
    params = []
    sql = """
        SELECT st.name, st.rank_title, a.att_date, a.status
        FROM attendance_staff a
        JOIN staff st ON st.id = a.staff_id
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
    else:
        sql += " AND DATE_FORMAT(a.att_date, '%%Y-%%m') = %s"
        params.append(month)

    if staff_id:
        sql += " AND st.id = %s"
        params.append(staff_id)
    sql += " ORDER BY a.att_date, st.name"
    return query(sql, params, fetchall=True)


@staff_bp.route("/report")
@login_required
def report():
    period = request.args.get("period", "daily")
    staff_id = request.args.get("staff_id", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _report_rows(period, staff_id, the_date, month)
    staff_members = query("SELECT id, name FROM staff ORDER BY name", fetchall=True)
    return render_template("staff_report.html", rows=rows, staff_members=staff_members, period=period,
                            staff_id=staff_id, the_date=the_date, month=month)


@staff_bp.route("/report/print")
@login_required
def report_print():
    period = request.args.get("period", "daily")
    staff_id = request.args.get("staff_id", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _report_rows(period, staff_id, the_date, month)
    return render_template("staff_report_print.html", rows=rows, period=period,
                            the_date=the_date, month=month, college=Config)


@staff_bp.route("/report/export")
@login_required
def report_export():
    period = request.args.get("period", "daily")
    staff_id = request.args.get("staff_id", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _report_rows(period, staff_id, the_date, month)

    wb = Workbook()
    ws = wb.active
    ws.title = "Staff Attendance"
    header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.merge_cells("A1:D1")
    ws["A1"] = f"{Config.COLLEGE_NAME} - Staff Attendance ({period.title()})"
    ws["A1"].font = Font(bold=True, size=13, color="2E7D32")
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.append([])
    headers = ["Name", "Rank", "Date", "Status"]
    ws.append(headers)
    for cell in ws[3]:
        cell.fill = header_fill
        cell.font = header_font

    for r in rows:
        ws.append([r["name"], r["rank_title"], str(r["att_date"]), r["status"]])

    autofit_columns(ws, min_width=12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"staff_attendance_{period}.xlsx",
                      mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
