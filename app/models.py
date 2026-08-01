from datetime import datetime
from app.extensions import db

class Driver(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    personal_id = db.Column(db.String(20), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    telegram = db.Column(db.String(50))
    cdl_expiry = db.Column(db.DateTime, nullable=True)
    medical_expiry = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # НОВЫЕ ПОЛЯ
    last_phone_call = db.Column(db.DateTime, nullable=True)
    active = db.Column(db.Boolean, default=True)

    # ИСПРАВЛЕННЫЕ relationship (было многоточие)
    inspections = db.relationship('Inspection', back_populates='driver', lazy=True, cascade='all, delete-orphan')
    documents = db.relationship('DriverDocument', back_populates='driver', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Driver {self.name}>'


class Truck(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fleet_number = db.Column(db.String(20), nullable=True)
    plate = db.Column(db.String(20), unique=True, nullable=False)
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    year = db.Column(db.Integer)
    vin = db.Column(db.String(50))
    reg_photo = db.Column(db.String(200))
    current_odometer = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    inspections = db.relationship('Inspection', back_populates='truck', lazy=True, cascade='all, delete-orphan')
    maintenances = db.relationship('Maintenance', back_populates='truck', lazy=True, cascade='all, delete-orphan')
    tasks = db.relationship('MaintenanceTask', back_populates='truck', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Truck {self.plate}>'


class Maintenance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    truck_id = db.Column(db.Integer, db.ForeignKey('truck.id'), nullable=False)
    type = db.Column(db.String(50))
    date = db.Column(db.DateTime, default=datetime.utcnow)
    odometer = db.Column(db.Integer)
    description = db.Column(db.Text)
    cost = db.Column(db.Float)
    next_due_odometer = db.Column(db.Integer)
    next_due_date = db.Column(db.DateTime)
    attachments = db.Column(db.String(200))
    notes = db.Column(db.Text)

    truck = db.relationship('Truck', back_populates='maintenances')

    def __repr__(self):
        return f'<Maintenance {self.type} for {self.truck.plate}>'


class MaintenanceTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    truck_id = db.Column(db.Integer, db.ForeignKey('truck.id'), nullable=False)
    type = db.Column(db.String(50))
    description = db.Column(db.Text)
    due_odometer = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    completed = db.Column(db.Boolean, default=False)

    truck = db.relationship('Truck', back_populates='tasks')

    def __repr__(self):
        return f'<Task {self.type} for {self.truck.plate}>'


class Inspection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    inspector = db.Column(db.String(100))
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    truck_id = db.Column(db.Integer, db.ForeignKey('truck.id'), nullable=False)
    location = db.Column(db.String(200))
    load_status = db.Column(db.String(50))
    odometer = db.Column(db.Integer, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    total_items = db.Column(db.Integer, default=0)
    ok_count = db.Column(db.Integer, default=0)
    defects = db.Column(db.Integer, default=0)
    needs_attn = db.Column(db.Integer, default=0)
    critical_defects = db.Column(db.Integer, default=0)
    score = db.Column(db.Integer, default=0)
    final_status = db.Column(db.String(20))
    items_json = db.Column(db.Text, default='{}')

    driver = db.relationship('Driver', back_populates='inspections')
    truck = db.relationship('Truck', back_populates='inspections')
    photos = db.relationship('InspectionPhoto', back_populates='inspection', lazy=True, cascade='all, delete-orphan')
    steps = db.relationship('InspectionStep', back_populates='inspection', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Inspection {self.id} - {self.driver.name}>'


class InspectionPhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.Integer, db.ForeignKey('inspection.id'), nullable=False)
    file_path = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.String(200))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    inspection = db.relationship('Inspection', back_populates='photos')


class DriverDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    doc_type = db.Column(db.String(50))
    file_path = db.Column(db.String(200), nullable=False)
    expiry_date = db.Column(db.DateTime, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)

    driver = db.relationship('Driver', back_populates='documents')


class InspectionStep(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.Integer, db.ForeignKey('inspection.id'), nullable=False)
    step_number = db.Column(db.Integer)
    item_name = db.Column(db.String(100))
    status = db.Column(db.String(50), default='Pending')
    photo_path = db.Column(db.String(200))
    pressure = db.Column(db.Float, nullable=True)
    expiry_date = db.Column(db.DateTime, nullable=True)
    comment = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    inspection = db.relationship('Inspection', back_populates='steps')


class Trailer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    truck_id = db.Column(db.Integer, db.ForeignKey('truck.id'), nullable=False)
    plate = db.Column(db.String(20), unique=True, nullable=False)
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    year = db.Column(db.Integer)
    vin = db.Column(db.String(50))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Trailer {self.plate}>'


class VehicleDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vehicle_type = db.Column(db.String(10), nullable=False)
    vehicle_id = db.Column(db.Integer, nullable=False)
    doc_type = db.Column(db.String(50), nullable=False)
    file_path = db.Column(db.String(200), nullable=False)
    expiry_date = db.Column(db.DateTime, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)

    def __repr__(self):
        return f'<VehicleDocument {self.doc_type} for {self.vehicle_type} {self.vehicle_id}>'