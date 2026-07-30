import os
import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from werkzeug.utils import secure_filename
from app.models import Inspection, InspectionPhoto, Driver, Truck, MaintenanceTask
from app.extensions import db
from app.services.maintenance_service import check_and_create_tasks
from datetime import datetime

inspections_bp = Blueprint('inspections', __name__)

# Обновлённый список пунктов инспекции (15 разделов)
INSPECTION_ITEMS = [
    {'section': '1. Driver Documents', 'items': ['CDL License', 'Medical Card', 'Logbook / ELD']},
    {'section': '2. Emergency Equipment', 'items': ['Fire Extinguisher', 'Triangles (3)', 'Spare Fuses']},
    {'section': '3. Engine Compartment', 'items': ['Oil Level', 'Coolant Level', 'Belts & Hoses', 'Leaks (Oil/Fluid)']},
    {'section': '4. Front of Tractor', 'items': ['Hood / Grille', 'Headlights (High/Low)', 'Turn Signals', 'Windshield (Cracks/Chips)']},
    {'section': '5. Driver Side', 'items': ['Left Steer Tire (Tread/Pressure/Damage)', 'Left Steer Rim', 'Left Mirror', 'Suspension (Leaf/Pneumatic)', 'Brake Hose']},
    {'section': '6. Passenger Side', 'items': ['Right Steer Tire (Tread/Pressure/Damage)', 'Right Steer Rim', 'Right Mirror', 'Suspension (Leaf/Pneumatic)', 'Brake Hose']},
    {'section': '7. Rear of Tractor', 'items': ['Brake Lights', 'Turn Signals', 'Mud Flaps']},
    {'section': '8. Coupling System', 'items': ['Fifth Wheel (Lubricated)', 'Kingpin (Locked)', 'Air Lines (Glad Hands)', 'Electrical Cable', 'Safety Chains']},
    {'section': '9. Trailer Front', 'items': ['Landing Gear (Raised)', 'ABS Light']},
    {'section': '10. Trailer Driver Side', 'items': ['Drive Tires (1-3) (Tread/Pressure/Damage)', 'Rims', 'Marker Lights', 'DOT Tape']},
    {'section': '11. Trailer Rear', 'items': ['Brake Lights', 'Turn Signals', 'Doors / Latches', 'Cargo Securement']},
    {'section': '12. Trailer Passenger Side', 'items': ['Drive Tires (4-6) (Tread/Pressure/Damage)', 'Rims', 'Marker Lights']},
    {'section': '13. In-Cab Inspection', 'items': ['Seat Belts', 'Horn (Air/Electric)', 'Wipers / Washers', 'Gauges (Oil/Temp)', 'No Warning Lights', 'Steering Play (Excessive > 10 deg)']},
    {'section': '14. Air Brake Test', 'items': ['Builds to 120-140 psi', 'Static Leak < 4 psi/min', 'Low Pressure Warning 55-60 psi', 'Parking Brake < 40 psi']},
    {'section': '15. Road Test', 'items': ['Smooth Acceleration', 'Straight-Line Braking', 'No Pulling to Side']}
]

def flatten_items():
    flat = []
    for sec in INSPECTION_ITEMS:
        for item in sec['items']:
            flat.append({'section': sec['section'], 'item': item})
    return flat

@inspections_bp.route('/new', methods=['GET', 'POST'])
def new_inspection():
    drivers = Driver.query.all()
    trucks = Truck.query.all()
    if request.method == 'POST':
        driver_id = request.form.get('driver_id', type=int)
        truck_id = request.form.get('truck_id', type=int)
        inspector = request.form.get('inspector', '')
        location = request.form.get('location', '')
        load_status = request.form.get('load_status', '')
        odometer = request.form.get('odometer', 0, type=int)
        notes = request.form.get('notes', '')

        if not driver_id or not truck_id:
            flash('Please select Driver and Truck', 'danger')
            return redirect(url_for('inspections.new_inspection'))

        # обновляем одометр трака
        truck = Truck.query.get(truck_id)
        if truck and odometer > truck.current_odometer:
            truck.current_odometer = odometer
            db.session.commit()

        # сбор статусов
        flat = flatten_items()
        total_items = len(flat)
        ok_count = 0
        defects = 0
        needs_attn = 0
        critical_defects = 0
        items_data = {}
        for idx, entry in enumerate(flat):
            key = f'item_{idx}'
            status = request.form.get(key, 'N/A')
            critical = request.form.get(f'{key}_critical', False) == 'on'
            items_data[entry['item']] = {'status': status, 'critical': critical}
            if status == 'OK' or status == 'N/A':
                ok_count += 1
            elif status == 'Defect':
                defects += 1
                if critical:
                    critical_defects += 1
            elif status == 'Needs Attention':
                needs_attn += 1
                if critical:
                    critical_defects += 1

        score = round((ok_count / total_items) * 100) if total_items > 0 else 0
        final_status = 'FAIL' if critical_defects > 0 else ('PASS' if score >= 90 else 'REVIEW')

        # создаём инспекцию
        inspection = Inspection(
            inspector=inspector,
            driver_id=driver_id,
            truck_id=truck_id,
            location=location,
            load_status=load_status,
            odometer=odometer,
            notes=notes,
            total_items=total_items,
            ok_count=ok_count,
            defects=defects,
            needs_attn=needs_attn,
            critical_defects=critical_defects,
            score=score,
            final_status=final_status,
            items_json=json.dumps(items_data)
        )
        db.session.add(inspection)
        db.session.commit()

        # --- Обработка фото (сохранение в папку трака) ---
        uploaded_files = request.files.getlist('photos')
        if uploaded_files and any(f.filename for f in uploaded_files):
            truck_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'trucks', str(truck_id), str(inspection.id))
            os.makedirs(truck_folder, exist_ok=True)
            
            for file in uploaded_files:
                if file and file.filename:
                    filename = secure_filename(file.filename)
                    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
                    name, ext = os.path.splitext(filename)
                    new_filename = f"{timestamp}_{name}{ext}"
                    filepath = os.path.join(truck_folder, new_filename)
                    file.save(filepath)
                    relative_path = os.path.join('trucks', str(truck_id), str(inspection.id), new_filename)
                    photo = InspectionPhoto(inspection_id=inspection.id, file_path=relative_path)
                    db.session.add(photo)
            db.session.commit()

        # --- Автоматическое создание задач ТО ---
        check_and_create_tasks(truck)

        flash('Inspection saved!', 'success')
        return redirect(url_for('main.index'))

    return render_template('new_inspection.html',
                           items=flatten_items(),
                           drivers=drivers,
                           trucks=trucks)