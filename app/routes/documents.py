import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from werkzeug.utils import secure_filename
from app.models import Driver, DriverDocument
from app.extensions import db
from datetime import datetime

documents_bp = Blueprint('documents', __name__)

@documents_bp.route('/driver/<int:driver_id>/documents')
def documents_list(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    docs = DriverDocument.query.filter_by(driver_id=driver_id).all()
    return render_template('documents.html', driver=driver, docs=docs)

@documents_bp.route('/driver/<int:driver_id>/document/add', methods=['GET', 'POST'])
def add_document(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    if request.method == 'POST':
        doc_type = request.form.get('doc_type')
        expiry_date_str = request.form.get('expiry_date')
        expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d') if expiry_date_str else None
        notes = request.form.get('notes')
        file = request.files.get('file')
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
            doc = DriverDocument(
                driver_id=driver_id,
                doc_type=doc_type,
                file_path=filename,
                expiry_date=expiry_date,
                notes=notes
            )
            db.session.add(doc)
            db.session.commit()
            flash('Document uploaded', 'success')
            return redirect(url_for('documents.documents_list', driver_id=driver_id))
    return render_template('document_form.html', driver=driver)