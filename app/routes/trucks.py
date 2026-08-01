import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from werkzeug.utils import secure_filename
from app.models import Truck
from app.extensions import db

trucks_bp = Blueprint('trucks', __name__)

@trucks_bp.route('/trucks')
def trucks_list():
    trucks = Truck.query.all()
    return render_template('trucks.html', trucks=trucks)

@trucks_bp.route('/truck/add', methods=['GET', 'POST'])
def add_truck():
    if request.method == 'POST':
        fleet_number = request.form.get('fleet_number', '')
        plate = request.form.get('plate')
        brand = request.form.get('brand')
        model = request.form.get('model')
        year = request.form.get('year', type=int)
        vin = request.form.get('vin')
        current_odometer = request.form.get('current_odometer', 0, type=int)
        notes = request.form.get('notes')
        file = request.files.get('reg_photo')
        filename = None
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
        if not plate:
            flash('Plate is required', 'danger')
            return render_template('truck_form.html')
        # Проверка уникальности fleet_number, если заполнен
        if fleet_number and Truck.query.filter_by(fleet_number=fleet_number).first():
            flash('Fleet number already exists', 'danger')
            return render_template('truck_form.html')
        truck = Truck(
            fleet_number=fleet_number,
            plate=plate,
            brand=brand,
            model=model,
            year=year,
            vin=vin,
            current_odometer=current_odometer,
            reg_photo=filename,
            notes=notes
        )
        db.session.add(truck)
        db.session.commit()
        flash('Truck added', 'success')
        return redirect(url_for('trucks.trucks_list'))
    return render_template('truck_form.html')

@trucks_bp.route('/truck/edit/<int:id>', methods=['GET', 'POST'])
def edit_truck(id):
    truck = Truck.query.get_or_404(id)
    if request.method == 'POST':
        fleet_number = request.form.get('fleet_number', '')
        plate = request.form.get('plate')
        brand = request.form.get('brand')
        model = request.form.get('model')
        year = request.form.get('year', type=int)
        vin = request.form.get('vin')
        current_odometer = request.form.get('current_odometer', 0, type=int)
        notes = request.form.get('notes')
        file = request.files.get('reg_photo')
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
            truck.reg_photo = filename
        if not plate:
            flash('Plate is required', 'danger')
            return render_template('truck_form.html', truck=truck)
        # Проверка уникальности, если fleet_number изменился
        if fleet_number and fleet_number != truck.fleet_number:
            if Truck.query.filter_by(fleet_number=fleet_number).first():
                flash('Fleet number already exists', 'danger')
                return render_template('truck_form.html', truck=truck)
        truck.fleet_number = fleet_number
        truck.plate = plate
        truck.brand = brand
        truck.model = model
        truck.year = year
        truck.vin = vin
        truck.current_odometer = current_odometer
        truck.notes = notes
        db.session.commit()
        flash('Truck updated', 'success')
        return redirect(url_for('trucks.trucks_list'))
    return render_template('truck_form.html', truck=truck)

@trucks_bp.route('/truck/delete/<int:id>')
def delete_truck(id):
    truck = Truck.query.get_or_404(id)
    db.session.delete(truck)
    db.session.commit()
    flash('Truck deleted', 'success')
    return redirect(url_for('trucks.trucks_list'))