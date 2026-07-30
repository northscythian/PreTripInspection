from flask import Blueprint, render_template
from app.models import Inspection, MaintenanceTask, DriverDocument
from app.extensions import db
from datetime import datetime, timedelta

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    inspections = Inspection.query.order_by(Inspection.date.desc()).limit(10).all()
    total = Inspection.query.count()
    pass_count = Inspection.query.filter_by(final_status='PASS').count()
    fail_count = Inspection.query.filter_by(final_status='FAIL').count()
    review_count = Inspection.query.filter_by(final_status='REVIEW').count()

    # Напоминания по ТО (задачи)
    pending_tasks = MaintenanceTask.query.filter_by(completed=False).all()

    # Документы с истекающим сроком (в течение 30 дней)
    today = datetime.utcnow()
    threshold = today + timedelta(days=30)
    expiring_docs = DriverDocument.query.filter(DriverDocument.expiry_date <= threshold, DriverDocument.expiry_date >= today).all()

    return render_template('index.html',
                           inspections=inspections,
                           total=total,
                           pass_count=pass_count,
                           fail_count=fail_count,
                           review_count=review_count,
                           pending_tasks=pending_tasks,
                           expiring_docs=expiring_docs)

@main_bp.route('/log')
def log():
    inspections = Inspection.query.order_by(Inspection.date.desc()).all()
    return render_template('log.html', inspections=inspections)

@main_bp.route('/inspection/<int:id>')
def view_inspection(id):
    import json
    inspection = Inspection.query.get_or_404(id)
    items_data = json.loads(inspection.items_json)
    return render_template('view_inspection.html', inspection=inspection, items_data=items_data)