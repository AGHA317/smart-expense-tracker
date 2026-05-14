"""
Monthly reports.
"""
from datetime import date
from flask import Blueprint, render_template, request, g, jsonify

from models import ReportManager
from .auth import login_required


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@login_required
def index():
    today = date.today()
    year = request.args.get("year", type=int) or today.year
    month = request.args.get("month", type=int) or today.month

    rm = ReportManager(g.user.id)
    report = rm.monthly_report(year, month)
    return render_template("reports.html", report=report,
                           year=year, month=month)


@reports_bp.route("/api/monthly")
@login_required
def api_monthly():
    today = date.today()
    year = request.args.get("year", type=int) or today.year
    month = request.args.get("month", type=int) or today.month
    rm = ReportManager(g.user.id)
    return jsonify(rm.monthly_report(year, month))
