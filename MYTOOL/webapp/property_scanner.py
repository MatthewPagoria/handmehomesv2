from flask import Blueprint, render_template, request, flash
from flask_login import login_required

property_scanner = Blueprint('property_scanner', __name__)

@property_scanner.route('/property_scanner')
@login_required
def property_scanner_page():
    """Property scanner page for bulk analysis"""
    return render_template('property_scanner.html', title='Property Scanner')

@property_scanner.route('/property_scanner/scan', methods=['POST'])
@login_required
def scan_properties():
    """Handle bulk property scanning"""
    zip_code = request.form.get('zip_code', '').strip()
    if not zip_code:
        flash('Please enter a ZIP code to scan', 'danger')
        return render_template('property_scanner.html', title='Property Scanner')
    
    flash(f'Scanning properties in {zip_code}...', 'info')
    return render_template('property_scanner.html', title='Property Scanner')
