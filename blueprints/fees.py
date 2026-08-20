from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import query
from config import Config
from blueprints.auth import login_required

fees_bp = Blueprint("fees", __name__, url_prefix="/fees")


@fees_bp.route("/")
@login_required
def list_fees():
    trade_filter = request.args.get("trade", "")
    shift_filter = request.args.get("shift", "")
    only_due = request.args.get("due_only", "")

    sql = """
        SELECT f.id AS fee_id, f.year_number, f.due_date, f.paid, f.paid_date, f.amount,
               s.id AS student_id, s.name, s.father_name, s.roll_no, s.trade, s.shift, s.duration_years
        FROM fees f
        JOIN students s ON s.id = f.student_id
        WHERE s.status = 'Active'
    """
    params = []
    if trade_filter:
        sql += " AND s.trade = %s"
        params.append(trade_filter)
    if shift_filter:
        sql += " AND s.shift = %s"
        params.append(shift_filter)
    if only_due:
        sql += " AND f.paid = 0 AND f.due_date <= %s"
        params.append(date.today().isoformat())
    sql += " ORDER BY f.due_date, s.name"

    rows = query(sql, params, fetchall=True)
    today = date.today()
    for r in rows:
        if r["paid"]:
            r["fee_status"] = "paid"
        elif r["due_date"] <= today:
            r["fee_status"] = "due"
        else:
            r["fee_status"] = "upcoming"

    due_count = sum(1 for r in rows if r["fee_status"] == "due")

    return render_template(
        "fees.html", rows=rows, trades=Config.TRADES,
        trade_filter=trade_filter, shift_filter=shift_filter,
        only_due=only_due, due_count=due_count, today=today,
    )


@fees_bp.route("/toggle/<int:fee_id>", methods=["POST"])
@login_required
def toggle_paid(fee_id):
    fee = query("SELECT * FROM fees WHERE id=%s", (fee_id,), fetchone=True)
    if not fee:
        flash("Fee record not found.", "danger")
        return redirect(url_for("fees.list_fees"))

    new_paid = 0 if fee["paid"] else 1
    paid_date = date.today().isoformat() if new_paid else None
    query(
        "UPDATE fees SET paid=%s, paid_date=%s WHERE id=%s",
        (new_paid, paid_date, fee_id), commit=True,
    )
    flash("Fee status updated.", "success")
    return redirect(request.referrer or url_for("fees.list_fees"))
