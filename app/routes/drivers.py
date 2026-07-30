from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import Driver
from app.extensions import db

drivers_bp = Blueprint('drivers', __name__)

@drivers_bp.route('/drivers')
def drivers_list():
    drivers = Driver.query.all()
    return render_template('drivers.html', drivers=drivers)

@drivers_bp.route('/driver/add', methods=['GET', 'POST'])
def add_driver():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        telegram = request.form.get('telegram')
        notes = request.form.get('notes')
        if name:
            driver = Driver(name=name, phone=phone, telegram=telegram, notes=notes)
            db.session.add(driver)
            db.session.commit()
            flash('Driver added', 'success')
            return redirect(url_for('drivers.drivers_list'))
    return render_template('driver_form.html')

@drivers_bp.route('/driver/edit/<int:id>', methods=['GET', 'POST'])
def edit_driver(id):
    driver = Driver.query.get_or_404(id)
    if request.method == 'POST':
        driver.name = request.form.get('name')
        driver.phone = request.form.get('phone')
        driver.telegram = request.form.get('telegram')
        driver.notes = request.form.get('notes')
        db.session.commit()
        flash('Driver updated', 'success')
        return redirect(url_for('drivers.drivers_list'))
    return render_template('driver_form.html', driver=driver)

@drivers_bp.route('/driver/delete/<int:id>')
def delete_driver(id):
    driver = Driver.query.get_or_404(id)
    db.session.delete(driver)
    db.session.commit()
    flash('Driver deleted', 'success')
    return redirect(url_for('drivers.drivers_list'))