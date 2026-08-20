import io
from datetime import date, datetime, timedelta
from flask import (Blueprint, render_template, request, redirect, url_for,
                    flash, send_file, jsonify)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from db import query
from config import Config
from blueprints.auth import login_required
from utils import autofit_columns

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@attendance_bp.route("/", methods=["GET"])
@login_required
def mark_page():
    trade = request.args.get("trade", Config.TRADES[0])
    shift = request.args.get("shift", "Morning")
    att_date = request.args.get("date", date.today().isoformat())

    students = query(
        "SELECT * FROM students WHERE trade=%s AND shift=%s AND status='Active' ORDER BY name",
        (trade, shift), fetchall=True,
    )
    existing = query(
        "SELECT student_id, status FROM attendance_students WHERE trade=%s AND shift=%s AND att_date=%s",
        (trade, shift, att_date), fetchall=True,
    )
    status_map = {row["student_id"]: row["status"] for row in existing}

    return render_template(
        "attendance.html",
        students=students,
        trades=Config.TRADES,
        trade=trade,
        shift=shift,
        att_date=att_date,
        status_map=status_map,
    )


@attendance_bp.route("/save", methods=["POST"])
@login_required
def save_attendance():
    trade = request.form.get("trade")
    shift = request.form.get("shift")
    att_date = request.form.get("date")
    student_ids = request.form.getlist("student_id")

    for sid in student_ids:
        status = request.form.get(f"status_{sid}", "Absent")
        query(
            """INSERT INTO attendance_students (student_id, trade, shift, att_date, status)
               VALUES (%s,%s,%s,%s,%s)
               ON DUPLICATE KEY UPDATE status=VALUES(status), trade=VALUES(trade), shift=VALUES(shift)""",
            (sid, trade, shift, att_date, status),
            commit=True,
        )
    flash(f"Attendance saved for {trade} - {shift} on {att_date}.", "success")
    return redirect(url_for("attendance.mark_page", trade=trade, shift=shift, date=att_date))


@attendance_bp.route("/view", methods=["GET"])
@login_required
def view_report():
    report_type = request.args.get("type", "daily")  # daily / monthly
    trade = request.args.get("trade", "")             # blank = all trades
    shift = request.args.get("shift", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _build_report_rows(report_type, trade, shift, the_date, month)

    return render_template(
        "attendance_report.html",
        rows=rows,
        report_type=report_type,
        trade=trade,
        shift=shift,
        the_date=the_date,
        month=month,
        trades=Config.TRADES,
    )


def _build_report_rows(report_type, trade, shift, the_date, month):
    params = []
    if report_type == "daily":
        date_cond = "a.att_date = %s"
        params.append(the_date)
    else:
        date_cond = "DATE_FORMAT(a.att_date, '%%Y-%%m') = %s"
        params.append(month)

    sql = f"""
        SELECT s.roll_no, s.name, s.father_name, a.trade, a.shift, a.att_date, a.status
        FROM attendance_students a
        JOIN students s ON s.id = a.student_id
        WHERE {date_cond}
    """
    if trade:
        sql += " AND a.trade = %s"
        params.append(trade)
    if shift:
        sql += " AND a.shift = %s"
        params.append(shift)
    sql += " ORDER BY a.trade, a.shift, a.att_date, s.name"

    return query(sql, params, fetchall=True)


@attendance_bp.route("/export")
@login_required
def export_excel():
    report_type = request.args.get("type", "daily")
    trade = request.args.get("trade", "")
    shift = request.args.get("shift", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _build_report_rows(report_type, trade, shift, the_date, month)

    wb = Workbook()
    ws = wb.active
    ws.title = "Attendance"

    header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    title = f"{Config.COLLEGE_NAME} - Attendance Report"
    ws.merge_cells("A1:G1")
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=14, color="2E7D32")
    ws["A1"].alignment = Alignment(horizontal="center")

    subtitle_bits = [f"Type: {report_type.title()}"]
    if trade:
        subtitle_bits.append(f"Trade: {trade}")
    if shift:
        subtitle_bits.append(f"Shift: {shift}")
    subtitle_bits.append(f"Date/Month: {the_date if report_type=='daily' else month}")
    ws.merge_cells("A2:G2")
    ws["A2"] = " | ".join(subtitle_bits)
    ws["A2"].alignment = Alignment(horizontal="center")

    headers = ["Roll No", "Student Name", "Father Name", "Trade", "Shift", "Date", "Status"]
    ws.append([])
    ws.append(headers)
    for cell in ws[4]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for r in rows:
        ws.append([
            r["roll_no"], r["name"], r["father_name"], r["trade"], r["shift"],
            str(r["att_date"]), r["status"],
        ])

    autofit_columns(ws, min_width=12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    fname = f"attendance_{report_type}_{the_date if report_type=='daily' else month}.xlsx"
    return send_file(buf, as_attachment=True, download_name=fname,
                      mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@attendance_bp.route("/print")
@login_required
def print_report():
    report_type = request.args.get("type", "daily")
    trade = request.args.get("trade", "")
    shift = request.args.get("shift", "")
    the_date = request.args.get("date", date.today().isoformat())
    month = request.args.get("month", date.today().strftime("%Y-%m"))

    rows = _build_report_rows(report_type, trade, shift, the_date, month)
    return render_template(
        "attendance_print.html", rows=rows, report_type=report_type, trade=trade,
        shift=shift, the_date=the_date, month=month, college=Config,
    )


@attendance_bp.route("/chart-data")
@login_required
def chart_data():
    """Today vs Yesterday present-count per trade, for the dashboard chart."""
    today = date.today()
    yesterday = today - timedelta(days=1)

    labels = Config.TRADES
    today_counts = []
    yesterday_counts = []

    for t in labels:
        tc = query(
            "SELECT COUNT(*) AS c FROM attendance_students WHERE trade=%s AND att_date=%s AND status='Present'",
            (t, today.isoformat()), fetchone=True,
        )["c"]
        yc = query(
            "SELECT COUNT(*) AS c FROM attendance_students WHERE trade=%s AND att_date=%s AND status='Present'",
            (t, yesterday.isoformat()), fetchone=True,
        )["c"]
        today_counts.append(tc)
        yesterday_counts.append(yc)

    return jsonify({
        "labels": labels,
        "today": today_counts,
        "yesterday": yesterday_counts,
        "today_label": today.isoformat(),
        "yesterday_label": yesterday.isoformat(),
    })
