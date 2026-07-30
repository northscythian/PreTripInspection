from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import Truck, Maintenance, MaintenanceTask
from app.extensions import db
from datetime import datetime
import os
from werkzeug.utils import secure_filename
from flask import current_app

maintenance_bp = Blueprint('maintenance', __name__)

@maintenance_bp.route('/truck/<int:truck_id>/maintenance')
def maintenance_list(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    maintenances = Maintenance.query.filter_by(truck_id=truck_id).order_by(Maintenance.date.desc()).all()
    tasks = MaintenanceTask.query.filter_by(truck_id=truck_id, completed=False).all()
    return render_template('maintenances.html', truck=truck, maintenances=maintenances, tasks=tasks)

@maintenance_bp.route('/truck/<int:truck_id>/maintenance/add', methods=['GET', 'POST'])
def add_maintenance(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    if request.method == 'POST':
        type_m = request.form.get('type')
        date_str = request.form.get('date')
        date_m = datetime.strptime(date_str, '%Y-%m-%d') if date_str else datetime.utcnow()
        odometer = request.form.get('odometer', 0, type=int)
        description = request.form.get('description')
        cost = request.form.get('cost', 0, type=float)
        next_due_odometer = request.form.get('next_due_odometer', 0, type=int)
        next_due_date_str = request.form.get('next_due_date')
        next_due_date = datetime.strptime(next_due_date_str, '%Y-%m-%d') if next_due_date_str else None
        notes = request.form.get('notes')
        file = request.files.get('attachments')
        filename = None
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
        maint = Maintenance(
            truck_id=truck_id,
            type=type_m,
            date=date_m,
            odometer=odometer,
            description=description,
            cost=cost,
            next_due_odometer=next_due_odometer,
            next_due_date=next_due_date,
            attachments=filename,
            notes=notes
        )
        db.session.add(maint)
        db.session.commit()
        flash('Maintenance record added', 'success')
        return redirect(url_for('maintenance.maintenance_list', truck_id=truck_id))
    return render_template('maintenance_form.html', truck=truck)

@maintenance_bp.route('/task/complete/<int:task_id>')
def complete_task(task_id):
    task = MaintenanceTask.query.get_or_404(task_id)
    task.completed = True
    task.completed_at = datetime.utcnow()
    db.session.commit()
    flash('Task marked as completed', 'success')
    return redirect(request.referrer or url_for('main.index'))