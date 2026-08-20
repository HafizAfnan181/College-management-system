import io
import os
from datetime import date
from flask import Blueprint, render_template, send_file
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from db import query
from config import Config
from blueprints.auth import login_required
from utils import autofit_columns

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def home():
    total_students = query("SELECT COUNT(*) c FROM students WHERE status='Active'", fetchone=True)["c"]
    total_teachers = query("SELECT COUNT(*) c FROM teachers", fetchone=True)["c"]
    total_staff = query("SELECT COUNT(*) c FROM staff", fetchone=True)["c"]

    today = date.today().isoformat()
    present_today = query(
        "SELECT COUNT(*) c FROM attendance_students WHERE att_date=%s AND status='Present'",
        (today,), fetchone=True,
    )["c"]

    # Per-trade totals for quick cards
    trade_totals = []
    for t in Config.TRADES:
        total = query("SELECT COUNT(*) c FROM students WHERE trade=%s AND status='Active'", (t,), fetchone=True)["c"]
        present = query(
            "SELECT COUNT(*) c FROM attendance_students WHERE trade=%s AND att_date=%s AND status='Present'",
            (t, today), fetchone=True,
        )["c"]
        trade_totals.append({"trade": t, "total": total, "present": present})

    # Fees due today or overdue
    fees_due = query(
        """SELECT COUNT(*) c FROM fees f JOIN students s ON s.id=f.student_id
           WHERE f.paid=0 AND f.due_date <= %s AND s.status='Active'""",
        (today,), fetchone=True,
    )["c"]

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_teachers=total_teachers,
        total_staff=total_staff,
        present_today=present_today,
        trade_totals=trade_totals,
        fees_due=fees_due,
        today=today,
    )


@dashboard_bp.route("/backup")
@login_required
def backup_excel():
    """Full database backup as a multi-sheet Excel workbook."""
    wb = Workbook()
    wb.remove(wb.active)

    tables = {
        "Students": "SELECT id,name,father_name,roll_no,cnic,dob,phone,father_contact,admission_date,trade,shift,address,duration_years,status FROM students",
        "Attendance_Students": "SELECT student_id,trade,shift,att_date,status FROM attendance_students",
        "Fees": "SELECT student_id,year_number,due_date,paid,paid_date,amount FROM fees",
        "Teachers": "SELECT id,name,contact_no,rank_title,trade FROM teachers",
        "Attendance_Teachers": "SELECT teacher_id,att_date,status FROM attendance_teachers",
        "Staff": "SELECT id,name,contact_no,rank_title FROM staff",
        "Attendance_Staff": "SELECT staff_id,att_date,status FROM attendance_staff",
    }

    header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    for sheet_name, sql in tables.items():
        ws = wb.create_sheet(sheet_name)
        rows = query(sql, fetchall=True)
        if rows:
            headers = list(rows[0].keys())
            ws.append(headers)
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")
            for r in rows:
                ws.append([str(v) if v is not None else "" for v in r.values()])
            autofit_columns(ws, min_width=10)
        else:
            ws.append(["No data"])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    # Also save a copy in /backups for local record-keeping
    os.makedirs(Config.BACKUP_FOLDER, exist_ok=True)
    fname = f"gtti_backup_{date.today().isoformat()}.xlsx"
    with open(os.path.join(Config.BACKUP_FOLDER, fname), "wb") as f:
        f.write(buf.getvalue())
    buf.seek(0)

    return send_file(buf, as_attachment=True, download_name=fname,
                      mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
