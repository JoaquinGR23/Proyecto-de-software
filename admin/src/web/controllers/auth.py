from flask import Blueprint
from flask import render_template, request, redirect, url_for
from src.core.Repository.usuarios_repository import autenticar_usuario
#from src.core import auth

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.get('/')
def login():
    return render_template('auth/login.html')

@bp.post('/authenticate')
def authenticate():
    params = request.form
    user = autenticar_usuario(params['username'], params['password'])
    #print(params)
    if user is None:
        return Flash('Usuario o contraseña incorrectos', 'error')   
    else:
        session['user_id'] = user.id
    return redirect(url_for('admin.dashboard'))

@bp.get('/logout')
def logout():
    return redirect(url_for('auth.login'))
