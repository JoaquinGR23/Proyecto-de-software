from flask import Blueprint
from flask import render_template, request, redirect, url_for, flash
from flask import session
import logging

from src.core.services.login_service import autenticar_usuario, desloguear_usuario
from src.core.services.session_service import inicializar_sesion_con_usuario

bp = Blueprint('auth', __name__, url_prefix='/auth')


@bp.get('/')
def login():
    """Renderiza la página de inicio de sesión."""
    return render_template('auth/login.html')


@bp.post('/authenticate')
def authenticate():
    """Autentica al usuario y redirige a la página correspondiente."""
    logger = logging.getLogger(__name__)

    params = request.form
    email = params.get('email', '')
    user = autenticar_usuario(email, params.get('password', ''))

    if not user:
        logger.warning("Login web fallo email=%s motivo=credenciales_invalidas", email)
        flash('Usuario o contraseña incorrectos', 'error')
        return redirect(url_for('auth.login'))
    elif not user.activo:
        logger.warning("Login web fallo email=%s motivo=usuario_inactivo", email)
        flash('Usuario inactivo', 'error')
        return redirect(url_for('auth.login'))
    elif user.rol.nombre != 'Administrador':
        logger.warning("Login web fallo email=%s motivo=no_es_admin", email)
        flash('Este sitio está disponible solo para Administradores', 'error')
        return redirect(url_for('auth.login'))
    # Inicializamos la sesión con los datos del usuario
    inicializar_sesion_con_usuario(user, session)

    logger.info("Login web éxito actor_id=%d email=%s rol=%s", user.id, user.email, user.rol.nombre)
    return redirect(url_for('admin.dashboard'))


@bp.post('/logout')
def logout():
    """Cierra la sesión del usuario y redirige a la página de inicio de sesión."""
    logger = logging.getLogger(__name__)

    user_id = session.get('user_id')
    
    # Obtener email ANTES de limpiar la sesión (ya está en session['email'])
    email = session.get('email', 'desconocido')

    if user_id:
        desloguear_usuario(session)
        flash('Cierre de sesión exitoso', 'success')
        logger.info("Logout web actor_id=%d email=%s", user_id, email)
    else:
        flash('No has iniciado sesión', 'info')
    return redirect(url_for('auth.login'))

