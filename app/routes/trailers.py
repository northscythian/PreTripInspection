from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, Trailer, Truck
from app.extensions import db

trailers_bp = Blueprint('trailers', __name__, url_prefix='/trailers')

@trailers_bp.route('/')
def index():
    trailers = Trailer.query.order_by(Trailer.created_at.desc()).all()
    return render_template('trailers.html', trailers=trailers)

@trailers_bp.route('/new', methods=['GET', 'POST'])
def new():
    trucks = Truck.query.all()
    if request.method == 'POST':
        plate = request.form.get('plate')
        truck_id = request.form.get('truck_id', type=int)
        brand = request.form.get('brand')
        model = request.form.get('model')
        year = request.form.get('year', type=int)
        vin = request.form.get('vin')
        notes = request.form.get('notes')

        if not plate or not truck_id:
            flash('Plate and Truck are required', 'danger')
            return redirect(url_for('trailers.new'))

        trailer = Trailer(
            plate=plate,
            truck_id=truck_id,
            brand=brand,
            model=model,
            year=year,
            vin=vin,
            notes=notes
        )
        db.session.add(trailer)
        db.session.commit()
        flash('Trailer added!', 'success')
        return redirect(url_for('trailers.index'))

    return render_template('trailer_form.html', trucks=trucks, trailer=None)

@trailers_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    trailer = Trailer.query.get_or_404(id)
    trucks = Truck.query.all()
    if request.method == 'POST':
        trailer.plate = request.form.get('plate')
        trailer.truck_id = request.form.get('truck_id', type=int)
        trailer.brand = request.form.get('brand')
        trailer.model = request.form.get('model')
        trailer.year = request.form.get('year', type=int)
        trailer.vin = request.form.get('vin')
        trailer.notes = request.form.get('notes')
        db.session.commit()
        flash('Trailer updated!', 'success')
        return redirect(url_for('trailers.index'))

    return render_template('trailer_form.html', trucks=trucks, trailer=trailer)

@trailers_bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    trailer = Trailer.query.get_or_404(id)
    db.session.delete(trailer)
    db.session.commit()
    flash('Trailer deleted!', 'success')
    return redirect(url_for('trailers.index'))