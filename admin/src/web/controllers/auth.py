from flask import Blueprint
from flask import render_template, request, redirect, url_for, flash
from flask import session
import requests
#from src.core import auth

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.get('/')
def login():
    return render_template('auth/login.html')

@bp.post('/authenticate')
def authenticate():
    params = request.form
    respuesta = requests.post( url_for('api.api_login', _external=True), json={
        'email': params['email'],
        'password': params['password']
    })

    if respuesta.status_code != 200:
        flash('Usuario o contraseña incorrectos', 'error')
        return redirect(url_for('auth.login'))

    datos = respuesta.json()
    session['user_id'] = datos['user_id']
    session['nombre_completo'] = f"{datos['nombre']} {datos['apellido']}"
    session['rol_nombre'] = datos['rol']
    session['iniciales'] = f"{datos['nombre'][0]}{datos['apellido'][0]}"
    return redirect(url_for('admin.dashboard'))

@bp.get('/logout')
def logout():
    if 'user_id' in session:
        session.pop('user_id', None)
        session.pop('nombre_completo', None)
        session.pop('rol_nombre', None)
        session.pop('iniciales', None)
        session.clear()
        flash('Cierre de sesión exitoso', 'success')
    else:
        flash('No has iniciado sesión', 'info')
    return redirect(url_for('auth.login'))

