from flask import Blueprint
from flask import render_template, request, redirect, url_for, flash
from flask import session
from src.core.services.login_service import autenticar_usuario, desloguear_usuario
from src.core.services.session_service import inicializar_sesion_con_usuario
import requests
from src.core.Repository.ajuste_repository import obtener_ajustes
#from src.core import auth

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.get('/')
def login():
    """Renderiza la página de inicio de sesión."""
    return render_template('auth/login.html')

@bp.post('/authenticate')
def authenticate():
    """Autentica al usuario y redirige a la página correspondiente."""
    params = request.form
    user = autenticar_usuario(params['email'], params['password'])

    if not user:
        flash('Usuario o contraseña incorrectos', 'error')
        return redirect(url_for('auth.login'))
    elif not user.activo:
        flash('Usuario inactivo', 'error')
        return redirect(url_for('auth.login'))
    elif user.rol_id != 1:
        flash('Este sitio está disponible solo para Administradores', 'error')
        return redirect(url_for('auth.login'))
    # Inicializamos la sesión con los datos del usuario
    inicializar_sesion_con_usuario(user, session)
    ajustes = obtener_ajustes()
    if ajustes and ajustes.sitio_deshabilitado and user.rol and user.rol.nombre == "Administrador":
        return redirect(url_for('admin.ajustes_form'))
    return redirect(url_for('admin.dashboard'))

    
@bp.get('/logout')
def logout():
    """Cierra la sesión del usuario y redirige a la página de inicio de sesión."""
    if 'user_id' in session:
        desloguear_usuario(session)
        flash('Cierre de sesión exitoso', 'success')
    else:
        flash('No has iniciado sesión', 'info')
    return redirect(url_for('auth.login'))

