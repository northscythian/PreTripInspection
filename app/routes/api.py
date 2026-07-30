from flask import Blueprint, request, jsonify, abort, current_app
from app.models import Inspection, Driver, Truck, Maintenance, MaintenanceTask, InspectionPhoto
from app.extensions import db
from datetime import datetime
import json

api_bp = Blueprint('api', __name__)

def require_api_key():
    key = request.headers.get('X-API-Key')
    if key != current_app.config['API_KEY']:
        abort(401)

@api_bp.route('/inspections', methods=['GET'])
def get_inspections():
    require_api_key()
    inspections = Inspection.query.order_by(Inspection.date.desc()).all()
    result = []
    for i in inspections:
        result.append({
            'id': i.id,
            'date': i.date.isoformat(),
            'inspector': i.inspector,
            'driver': i.driver.name if i.driver else None,
            'truck_plate': i.truck.plate if i.truck else None,
            'score': i.score,
            'status': i.final_status
        })
    return jsonify(result)

@api_bp.route('/inspections', methods=['POST'])
def create_inspection():
    require_api_key()
    data = request.get_json()
    # валидация
    if not data.get('driver_id') or not data.get('truck_id'):
        return jsonify({'error': 'driver_id and truck_id required'}), 400

    # создаём инспекцию (упрощённо, без деталей пунктов)
    insp = Inspection(
        inspector=data.get('inspector', 'API'),
        driver_id=data['driver_id'],
        truck_id=data['truck_id'],
        location=data.get('location', ''),
        load_status=data.get('load_status', ''),
        odometer=data.get('odometer', 0),
        notes=data.get('notes', ''),
        items_json='{}'  # можно передать через поле items
    )
    db.session.add(insp)
    db.session.commit()
    return jsonify({'id': insp.id}), 201

@api_bp.route('/drivers', methods=['GET'])
def get_drivers():
    require_api_key()
    drivers = Driver.query.all()
    return jsonify([{'id': d.id, 'name': d.name, 'phone': d.phone, 'telegram': d.telegram} for d in drivers])

@api_bp.route('/trucks', methods=['GET'])
def get_trucks():
    require_api_key()
    trucks = Truck.query.all()
    return jsonify([{'id': t.id, 'plate': t.plate, 'brand': t.brand, 'model': t.model, 'current_odometer': t.current_odometer} for t in trucks])

@api_bp.route('/truck/<int:truck_id>/maintenance', methods=['GET'])
def get_maintenance(truck_id):
    require_api_key()
    maintenances = Maintenance.query.filter_by(truck_id=truck_id).all()
    return jsonify([{'id': m.id, 'type': m.type, 'date': m.date.isoformat(), 'odometer': m.odometer, 'cost': m.cost} for m in maintenances])

@api_bp.route('/maintenance', methods=['POST'])
def add_maintenance():
    require_api_key()
    data = request.get_json()
    # упрощённо
    # ... добавление записи ТО
    return jsonify({'status': 'ok'}), 201