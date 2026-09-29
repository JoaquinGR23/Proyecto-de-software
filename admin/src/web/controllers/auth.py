from flask import Blueprint
from flask import render_template, request, redirect, url_for, flash
from flask import session
from src.core.services.login_service import autenticar_usuario, desloguear_usuario
import requests
#from src.core import auth

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.get('/')
def login():
    return render_template('auth/login.html')

@bp.post('/authenticate')
def authenticate():
    params = request.form
    user = autenticar_usuario(params['email'], params['password'])

    if not user:
        flash('Usuario o contraseña incorrectos', 'error')
        return redirect(url_for('auth.login'))

    session['user_id'] = user.id
    session['nombre_completo'] = f"{user.nombre} {user.apellido}"
    session['rol_nombre'] = user.rol.nombre
    session['iniciales'] = f"{user.nombre[0]}{user.apellido[0]}"
    return redirect(url_for('admin.dashboard'))

    
@bp.get('/logout')
def logout():
    if 'user_id' in session:
        desloguear_usuario(session)
        flash('Cierre de sesión exitoso', 'success')
    else:
        flash('No has iniciado sesión', 'info')
    return redirect(url_for('auth.login'))

