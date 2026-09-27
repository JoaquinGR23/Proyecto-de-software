from flask import Blueprint
from flask import render_template, request, redirect, url_for, flash, session
from src.core.Repository.usuarios_repository import autenticar_usuario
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
    session['user_name'] = datos['nombre']
    return redirect(url_for('admin.dashboard'))

@bp.get('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
