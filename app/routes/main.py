from flask import Blueprint, render_template, send_file
from app.models import Inspection, MaintenanceTask, DriverDocument, Truck, Driver, Maintenance
from app.extensions import db
from datetime import datetime, timedelta
import io
import openpyxl

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    inspections = Inspection.query.order_by(Inspection.date.desc()).limit(10).all()
    total = Inspection.query.count()
    pass_count = Inspection.query.filter_by(final_status='PASS').count()
    fail_count = Inspection.query.filter_by(final_status='FAIL').count()
    review_count = Inspection.query.filter_by(final_status='REVIEW').count()

    # --- Напоминания ---

    # 1. Документы с истекающим сроком (в течение 30 дней)
    today = datetime.utcnow()
    threshold = today + timedelta(days=30)
    expiring_docs = DriverDocument.query.filter(
        DriverDocument.expiry_date <= threshold,
        DriverDocument.expiry_date >= today
    ).all()

    # 2. Приближающееся ТО (замена масла/резины – если до следующего ТО осталось менее 5000 км)
    upcoming_maintenance = []
    trucks = Truck.query.all()
    for truck in trucks:
        # Берём последнюю запись ТО типа 'oil' или 'tires'
        last_oil = Maintenance.query.filter_by(truck_id=truck.id, type='oil').order_by(Maintenance.date.desc()).first()
        last_tires = Maintenance.query.filter_by(truck_id=truck.id, type='tires').order_by(Maintenance.date.desc()).first()

        if last_oil and last_oil.next_due_odometer:
            remaining = last_oil.next_due_odometer - truck.current_odometer
            if remaining < 5000 and remaining > 0:
                upcoming_maintenance.append({
                    'truck': truck.plate,
                    'type': 'Oil change',
                    'due_km': last_oil.next_due_odometer,
                    'current_km': truck.current_odometer,
                    'remaining': remaining
                })
        if last_tires and last_tires.next_due_odometer:
            remaining = last_tires.next_due_odometer - truck.current_odometer
            if remaining < 5000 and remaining > 0:
                upcoming_maintenance.append({
                    'truck': truck.plate,
                    'type': 'Tires replacement',
                    'due_km': last_tires.next_due_odometer,
                    'current_km': truck.current_odometer,
                    'remaining': remaining
                })

    # 3. Невыполненные задачи ТО
    pending_tasks = MaintenanceTask.query.filter_by(completed=False).all()

    return render_template('index.html',
                           inspections=inspections,
                           total=total,
                           pass_count=pass_count,
                           fail_count=fail_count,
                           review_count=review_count,
                           expiring_docs=expiring_docs,
                           upcoming_maintenance=upcoming_maintenance,
                           pending_tasks=pending_tasks)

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

# ------------------------------------------------------------
#  Экспорт в Excel
# ------------------------------------------------------------

@main_bp.route('/export/inspections')
def export_inspections():
    inspections = Inspection.query.all()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Inspections'
    headers = ['ID', 'Date', 'Inspector', 'Driver', 'Truck', 'Location', 'Load', 'Odometer', 'Score', 'Defects', 'Critical', 'Status']
    ws.append(headers)
    for i in inspections:
        ws.append([
            i.id,
            i.date.strftime('%Y-%m-%d %H:%M'),
            i.inspector,
            i.driver.name if i.driver else '',
            i.truck.plate if i.truck else '',
            i.location,
            i.load_status,
            i.odometer,
            i.score,
            i.defects,
            i.critical_defects,
            i.final_status
        ])
    for col in range(1, len(headers)+1):
        ws.column_dimensions[chr(64+col)].width = 15
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(output, download_name='inspections.xlsx', as_attachment=True)

@main_bp.route('/export/trucks')
def export_trucks():
    trucks = Truck.query.all()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Trucks'
    headers = ['Plate', 'Brand', 'Model', 'Year', 'VIN', 'Current Odometer', 'Notes']
    ws.append(headers)
    for t in trucks:
        ws.append([t.plate, t.brand, t.model, t.year, t.vin, t.current_odometer, t.notes])
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(output, download_name='trucks.xlsx', as_attachment=True)

@main_bp.route('/export/drivers')
def export_drivers():
    drivers = Driver.query.all()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Drivers'
    headers = ['Name', 'Phone', 'Telegram', 'Notes']
    ws.append(headers)
    for d in drivers:
        ws.append([d.name, d.phone, d.telegram, d.notes])
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(output, download_name='drivers.xlsx', as_attachment=True)