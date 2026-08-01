from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import Driver
from app.extensions import db
from datetime import datetime

drivers_bp = Blueprint('drivers', __name__)

# ============================
#  СПИСОК ВОДИТЕЛЕЙ
# ============================

@drivers_bp.route('/drivers')
def drivers_list():
    drivers = Driver.query.all()
    return render_template('drivers.html', drivers=drivers)

# ============================
#  ДОБАВЛЕНИЕ
# ============================

@drivers_bp.route('/driver/add', methods=['GET', 'POST'])
def add_driver():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        telegram = request.form.get('telegram')
        cdl_expiry_str = request.form.get('cdl_expiry')
        medical_expiry_str = request.form.get('medical_expiry')
        notes = request.form.get('notes')

        if not name:
            flash('Name is required', 'danger')
            return render_template('driver_form.html')

        # Генерация personal_id
        last_driver = Driver.query.order_by(Driver.id.desc()).first()
        if last_driver and last_driver.personal_id:
            try:
                last_num = int(last_driver.personal_id)
                new_num = last_num + 1
            except ValueError:
                new_num = 1
        else:
            new_num = 1
        personal_id = str(new_num).zfill(3)

        cdl_expiry = None
        if cdl_expiry_str:
            try:
                cdl_expiry = datetime.strptime(cdl_expiry_str, '%Y-%m-%d')
            except ValueError:
                pass
        medical_expiry = None
        if medical_expiry_str:
            try:
                medical_expiry = datetime.strptime(medical_expiry_str, '%Y-%m-%d')
            except ValueError:
                pass

        driver = Driver(
            personal_id=personal_id,
            name=name,
            phone=phone,
            telegram=telegram,
            cdl_expiry=cdl_expiry,
            medical_expiry=medical_expiry,
            notes=notes
        )
        db.session.add(driver)
        db.session.commit()
        flash(f'Driver {name} added with ID {personal_id}', 'success')
        return redirect(url_for('drivers.drivers_list'))

    return render_template('driver_form.html')

# ============================
#  РЕДАКТИРОВАНИЕ
# ============================

@drivers_bp.route('/driver/edit/<int:id>', methods=['GET', 'POST'])
def edit_driver(id):
    driver = Driver.query.get_or_404(id)
    if request.method == 'POST':
        driver.name = request.form.get('name')
        driver.phone = request.form.get('phone')
        driver.telegram = request.form.get('telegram')
        cdl_expiry_str = request.form.get('cdl_expiry')
        if cdl_expiry_str:
            try:
                driver.cdl_expiry = datetime.strptime(cdl_expiry_str, '%Y-%m-%d')
            except ValueError:
                driver.cdl_expiry = None
        else:
            driver.cdl_expiry = None
        medical_expiry_str = request.form.get('medical_expiry')
        if medical_expiry_str:
            try:
                driver.medical_expiry = datetime.strptime(medical_expiry_str, '%Y-%m-%d')
            except ValueError:
                driver.medical_expiry = None
        else:
            driver.medical_expiry = None
        driver.notes = request.form.get('notes')
        db.session.commit()
        flash('Driver updated', 'success')
        return redirect(url_for('drivers.drivers_list'))
    return render_template('driver_form.html', driver=driver)

# ============================
#  УДАЛЕНИЕ
# ============================

@drivers_bp.route('/driver/delete/<int:id>')
def delete_driver(id):
    driver = Driver.query.get_or_404(id)
    db.session.delete(driver)
    db.session.commit()
    flash('Driver deleted', 'success')
    return redirect(url_for('drivers.drivers_list'))

# ============================
#  ИМПОРТ ИЗ EXCEL (НОВЫЙ)
# ============================

@drivers_bp.route('/import', methods=['GET', 'POST'])
def import_drivers():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file or not file.filename.endswith(('.xlsx', '.xls')):
            flash('Please upload an Excel file (.xlsx or .xls)', 'danger')
            return redirect(url_for('drivers.import_drivers'))
        
        try:
            from openpyxl import load_workbook
        except ImportError:
            flash('openpyxl is not installed. Please install it: pip install openpyxl', 'danger')
            return redirect(url_for('drivers.import_drivers'))
        
        wb = load_workbook(file)
        ws = wb.active
        
        imported = 0
        errors = []
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not row[0]:
                continue
            try:
                personal_id = str(row[0]).strip()
                name = str(row[1]).strip() if row[1] else None
                phone = str(row[2]).strip() if row[2] else None
                # row[3] — CDL expiry, row[4] — Medical expiry (dates)
                cdl_expiry = row[3] if row[3] else None
                medical_expiry = row[4] if row[4] else None
                
                if not name:
                    errors.append(f"Row {row_idx}: missing name")
                    continue
                
                # Если personal_id не указан, генерируем автоматически
                if not personal_id:
                    last_driver = Driver.query.order_by(Driver.id.desc()).first()
                    if last_driver and last_driver.personal_id:
                        try:
                            last_num = int(last_driver.personal_id)
                            new_num = last_num + 1
                        except ValueError:
                            new_num = 1
                    else:
                        new_num = 1
                    personal_id = str(new_num).zfill(3)
                
                driver = Driver(
                    personal_id=personal_id,
                    name=name,
                    phone=phone,
                    cdl_expiry=cdl_expiry,
                    medical_expiry=medical_expiry
                )
                db.session.add(driver)
                imported += 1
            except Exception as e:
                errors.append(f"Row {row_idx}: {str(e)}")
        
        db.session.commit()
        flash(f'Imported {imported} drivers. Errors: {len(errors)}', 'success' if not errors else 'warning')
        if errors:
            flash('Errors: ' + '; '.join(errors[:5]), 'danger')
        return redirect(url_for('drivers.drivers_list'))
    
    return render_template('import_drivers.html')

# ============================
#  ОТМЕТКА ЗВОНКА (НОВЫЙ)
# ============================

@drivers_bp.route('/driver/<int:id>/call', methods=['POST'])
def log_call(id):
    driver = Driver.query.get_or_404(id)
    driver.last_phone_call = datetime.utcnow()
    db.session.commit()
    flash('Phone call logged!', 'success')
    return redirect(url_for('drivers.drivers_list'))