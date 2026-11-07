from flask import Blueprint, render_template, abort, session
from src.core.services.session_service import login_required
from src.core.Repository.usuarios_repository import obtener_usuario_por_id

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    """Muestra el panel de administración."""
    return render_template('admin/dashboard.html')

@admin_bp.route('/perfil')
@login_required
def perfil():
    """Muestra los datos del usuario autenticado (solo lectura)."""
    usuario = obtener_usuario_por_id(session['user_id'])
    if usuario is None:
        abort(404)
    return render_template('admin/perfil.html', usuario=usuario)



