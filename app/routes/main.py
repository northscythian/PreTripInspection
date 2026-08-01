from flask import Blueprint, render_template, send_file, request, current_app, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Inspection, MaintenanceTask, DriverDocument, Truck, Driver, Maintenance, InspectionStep
from app.extensions import db
from datetime import datetime, timedelta
import io
import openpyxl
import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import mm
from sqlalchemy import func

main_bp = Blueprint('main', __name__)

# ============================
#  ДАШБОРД
# ============================

@main_bp.route('/')
@login_required
def index():
    # ---- Статистика ----
    total_inspections = Inspection.query.count()
    total_drivers = Driver.query.count()
    total_trucks = Truck.query.count()

    today = datetime.utcnow().date()
    today_inspections = Inspection.query.filter(
        func.date(Inspection.date) == today
    ).count()

    pass_count = Inspection.query.filter_by(final_status='PASS').count()
    review_count = Inspection.query.filter_by(final_status='REVIEW').count()
    fail_count = Inspection.query.filter_by(final_status='FAIL').count()

    # ---- График за 7 дней (даты уже строки) ----
    week_ago = datetime.utcnow() - timedelta(days=7)
    daily_stats = db.session.query(
        func.date(Inspection.date).label('date'),
        func.count(Inspection.id).label('count')
    ).filter(Inspection.date >= week_ago).group_by(func.date(Inspection.date)).all()

    dates = [stat.date for stat in daily_stats]   # строки 'YYYY-MM-DD'
    counts = [stat.count for stat in daily_stats]

    # ---- Просроченные документы (30 дней) ----
    thirty_days_later = today + timedelta(days=30)
    expiring_cdl = Driver.query.filter(
        Driver.cdl_expiry.isnot(None),
        Driver.cdl_expiry <= thirty_days_later
    ).all()
    expiring_medical = Driver.query.filter(
        Driver.medical_expiry.isnot(None),
        Driver.medical_expiry <= thirty_days_later
    ).all()

    # ---- Последние 10 инспекций ----
    recent_inspections = Inspection.query.order_by(Inspection.date.desc()).limit(10).all()

    return render_template('dashboard.html',
        total_inspections=total_inspections,
        total_drivers=total_drivers,
        total_trucks=total_trucks,
        today_inspections=today_inspections,
        pass_count=pass_count,
        review_count=review_count,
        fail_count=fail_count,
        dates=dates,
        counts=counts,
        expiring_cdl=expiring_cdl,
        expiring_medical=expiring_medical,
        recent_inspections=recent_inspections
    )

# ============================
#  ЛОГ
# ============================

@main_bp.route('/log')
@login_required
def log():
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    driver_id = request.args.get('driver_id', type=int)
    truck_id = request.args.get('truck_id', type=int)
    status = request.args.get('status', '')

    query = Inspection.query

    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(Inspection.date >= date_from_obj)
        except ValueError:
            pass
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
            date_to_obj = date_to_obj + timedelta(days=1)
            query = query.filter(Inspection.date <= date_to_obj)
        except ValueError:
            pass
    if driver_id:
        query = query.filter(Inspection.driver_id == driver_id)
    if truck_id:
        query = query.filter(Inspection.truck_id == truck_id)
    if status:
        query = query.filter(Inspection.final_status == status)

    inspections = query.order_by(Inspection.date.desc()).all()
    drivers = Driver.query.order_by(Driver.name).all()
    trucks = Truck.query.order_by(Truck.plate).all()
    statuses = ['PASS', 'FAIL', 'REVIEW']

    return render_template('log.html',
                           inspections=inspections,
                           drivers=drivers,
                           trucks=trucks,
                           statuses=statuses,
                           date_from=date_from,
                           date_to=date_to,
                           selected_driver=driver_id,
                           selected_truck=truck_id,
                           selected_status=status)

# ============================
#  ПРОСМОТР ИНСПЕКЦИИ
# ============================

@main_bp.route('/inspection/<int:id>')
@login_required
def view_inspection(id):
    import json
    inspection = Inspection.query.get_or_404(id)
    items_data = json.loads(inspection.items_json)
    return render_template('view_inspection.html', inspection=inspection, items_data=items_data)

# ============================
#  ЭКСПОРТ В EXCEL
# ============================

@main_bp.route('/export/inspections')
@login_required
def export_inspections():
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    driver_id = request.args.get('driver_id', type=int)
    truck_id = request.args.get('truck_id', type=int)
    status = request.args.get('status', '')

    query = Inspection.query

    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(Inspection.date >= date_from_obj)
        except ValueError:
            pass
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
            date_to_obj = date_to_obj + timedelta(days=1)
            query = query.filter(Inspection.date <= date_to_obj)
        except ValueError:
            pass
    if driver_id:
        query = query.filter(Inspection.driver_id == driver_id)
    if truck_id:
        query = query.filter(Inspection.truck_id == truck_id)
    if status:
        query = query.filter(Inspection.final_status == status)

    inspections = query.order_by(Inspection.date.desc()).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Inspections'
    headers = ['ID', 'Date', 'Inspector', 'Driver', 'Truck', 'Location', 'Load', 'Odometer', 'Score', 'Defects', 'Critical', 'Status']
    ws.append(headers)
    for i in inspections:
        ws.append([
            i.id,
            i.date.strftime('%Y-%m-%d %H:%M') if i.date else '',
            i.inspector,
            i.driver.name if i.driver else '',
            i.truck.plate if i.truck else '',
            i.location or '',
            i.load_status or '',
            i.odometer or '',
            i.score or '',
            i.defects or '',
            i.critical_defects or '',
            i.final_status or ''
        ])
    for col in range(1, len(headers)+1):
        ws.column_dimensions[chr(64+col)].width = 15
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(output, download_name='inspections.xlsx', as_attachment=True)

@main_bp.route('/export/trucks')
@login_required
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
@login_required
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

# ============================
#  PDF-ОТЧЁТ
# ============================

@main_bp.route('/inspection/<int:id>/report')
@login_required
def inspection_report(id):
    inspection = Inspection.query.get_or_404(id)
    steps = InspectionStep.query.filter_by(inspection_id=id).order_by(InspectionStep.step_number).all()
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 20

    c.setFont("Helvetica-Bold", 16)
    c.drawString(20, y, f"Инспекция #{inspection.id}")
    y -= 20
    c.setFont("Helvetica", 12)
    c.drawString(20, y, f"Трак: {inspection.truck.plate}")
    c.drawString(200, y, f"Дата: {inspection.date.strftime('%Y-%m-%d %H:%M') if inspection.date else 'N/A'}")
    y -= 20
    c.drawString(20, y, f"Статус: {inspection.final_status}  |  Дефектов: {inspection.defects}")
    y -= 30

    for step in steps:
        if y < 50:
            c.showPage()
            y = height - 20
            c.setFont("Helvetica-Bold", 16)
            c.drawString(20, y, f"Инспекция #{inspection.id} (продолжение)")
            y -= 30

        c.setFont("Helvetica-Bold", 10)
        c.drawString(20, y, f"{step.step_number+1}. {step.item_name}")
        y -= 15
        c.setFont("Helvetica", 9)
        c.drawString(20, y, f"Статус: {step.status}")
        if step.pressure:
            c.drawString(100, y, f"Давление: {step.pressure} psi")
        if step.expiry_date:
            c.drawString(200, y, f"Истекает: {step.expiry_date.strftime('%Y-%m-%d')}")
        y -= 10
        if step.photo_path:
            img_path = os.path.join(current_app.config['UPLOAD_FOLDER'], step.photo_path)
            if os.path.exists(img_path):
                try:
                    img = ImageReader(img_path)
                    c.drawImage(img, 20, y-40, width=50*mm, height=40*mm, preserveAspectRatio=True)
                    y -= 50
                except Exception:
                    c.drawString(20, y, "[Фото недоступно]")
                    y -= 15
            else:
                c.drawString(20, y, "[Файл не найден]")
                y -= 15
        else:
            c.drawString(20, y, "Нет фото")
            y -= 15
        y -= 10
        c.line(20, y, width-20, y)
        y -= 10

    c.save()
    buffer.seek(0)
    return send_file(buffer, download_name=f'inspection_{id}_report.pdf', as_attachment=True)

# ============================
#  УДАЛЕНИЕ ИНСПЕКЦИИ
# ============================

@main_bp.route('/inspection/<int:id>/delete', methods=['POST'])
@login_required
def delete_inspection(id):
    inspection = Inspection.query.get_or_404(id)
    db.session.delete(inspection)
    db.session.commit()
    flash(f'Инспекция #{id} успешно удалена.', 'success')
    return redirect(url_for('main.log'))