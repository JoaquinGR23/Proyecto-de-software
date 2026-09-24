from flask import Blueprint, render_template
from src.core.database import db

# Todo lo que vayas a programar acá va a arrancar con /admin/...
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
def dashboard():
    # Esta es la pantalla principal del administrador
    return render_template('admin/dashboard.html')
