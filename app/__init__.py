import os
from flask import Flask
from app.config import Config
from app.extensions import db, migrate
from app.routes import main_bp, inspections_bp, drivers_bp, trucks_bp, maintenance_bp, documents_bp, api_bp, trailers_bp  # <-- ДОБАВИТЬ trailers_bp

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    app.register_blueprint(main_bp)
    app.register_blueprint(inspections_bp)
    app.register_blueprint(drivers_bp)
    app.register_blueprint(trucks_bp)
    app.register_blueprint(maintenance_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(trailers_bp)   # <-- ДОБАВИТЬ

    @app.context_processor
    def utility_processor():
        from datetime import datetime
        return {'now': datetime.utcnow}

    return app