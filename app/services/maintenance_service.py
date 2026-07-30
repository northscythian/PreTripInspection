from app.models import Maintenance, MaintenanceTask
from app.extensions import db

def check_and_create_tasks(truck):
    """Проверяет записи ТО и создаёт задачи при достижении пробега."""
    services = Maintenance.query.filter_by(truck_id=truck.id).filter(Maintenance.next_due_odometer.isnot(None)).all()
    for service in services:
        if truck.current_odometer >= service.next_due_odometer:
            existing = MaintenanceTask.query.filter_by(truck_id=truck.id, type=service.type, completed=False).first()
            if not existing:
                task = MaintenanceTask(
                    truck_id=truck.id,
                    type=service.type,
                    description=f"{service.type} due (last done at {service.odometer} km, threshold {service.next_due_odometer} km)",
                    due_odometer=service.next_due_odometer
                )
                db.session.add(task)
    db.session.commit()
