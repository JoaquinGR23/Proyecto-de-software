from functools import wraps
from flask import session, redirect, url_for, flash

def is_authenticated(session):
    return session.get('user_id') is not None

def login_required(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        if not is_authenticated(session):
            flash('Debes iniciar sesión para acceder al panel de administración', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorada