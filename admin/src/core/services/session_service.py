from functools import wraps
from flask import session, redirect, url_for, flash

def is_authenticated(session):
    """Verifica si el usuario está autenticado en la sesión. Devuelve True si está autenticado, False en caso contrario."""
    return session.get('user_id') is not None

def login_required(f):
    """Decorador para proteger rutas que requieren autenticación."""
    @wraps(f)
    def decorada(*args, **kwargs):
        if not is_authenticated(session):
            flash('Acceso denegado. Por favor, inicia sesión.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorada

def inicializar_sesion_con_usuario(usuario, session):
    """Inicializa la sesión con la información del usuario autenticado."""
    session.clear()
    session['user_id'] = usuario.id
    session['email'] = usuario.email
    session['nombre_completo'] = f"{usuario.nombre} {usuario.apellido}"
    session['rol_id'] = usuario.rol.id
    session['rol_nombre'] = usuario.rol.nombre
    session['iniciales'] = f"{usuario.nombre[0]}{usuario.apellido[0]}"
