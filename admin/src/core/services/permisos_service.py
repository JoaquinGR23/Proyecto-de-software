from src.core.Repository.roles_repository import rol_tiene_permiso
from flask import session, flash, abort
from functools import wraps

def tiene_permiso(modulo: str, accion: str) -> bool: 
    return rol_tiene_permiso(session.get('rol_id'), modulo, accion)
def es_admin() -> bool:
    return session.get('rol_id') == 1      

def permission_required(modulo: str, accion: str):
    def decorator(f):
        @wraps(f)
        def decorada(*args, **kwargs):
            if not tiene_permiso(modulo, accion):
                return abort(403)
            return f(*args, **kwargs)
        return decorada
    return decorator


def admin_permission_required(modulo: str, accion: str):
    def decorator(f):
        @wraps(f)
        def decorada(*args, **kwargs):
            if not es_admin() and not tiene_permiso(modulo, accion):
                return abort(403)
            return f(*args, **kwargs)
        return decorada
    return decorator


def solo_admin_required(f): # para que el acceso siga restringido aunque se le asigne el permiso a otro rol (por ejemplo `sectores.ver` a Sector Comedor, que necesita la API GET /api/sectors).
    """Permite el acceso únicamente a usuarios con rol Administrador; cualquier otro recibe 403."""
    @wraps(f)
    def decorada(*args, **kwargs):
        if not es_admin():
            return abort(403)
        return f(*args, **kwargs)
    return decorada