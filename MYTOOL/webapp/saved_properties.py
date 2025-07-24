from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required

saved_properties_bp = Blueprint('saved_properties', __name__)

@saved_properties_bp.route('/saved_properties')
@login_required
def saved_properties():
    """Redirect to user saved properties"""
    return redirect(url_for('user.saved_properties'))

@saved_properties_bp.route('/saved_properties/export')
@login_required
def export_properties():
    """Export saved properties (placeholder)"""
    return redirect(url_for('user.saved_properties'))
