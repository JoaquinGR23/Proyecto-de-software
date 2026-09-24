from flask import Blueprint
from flask import render_template, request

from src.core import auth

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.get('/login')
def login():
    return render_template('auth/login.html')

@bp.post('/authenticate')
def authenticate():
    params = request.form
    print(params)
    return render_template('home.html')


@bp.get('/logout')
def logout():
    pass
