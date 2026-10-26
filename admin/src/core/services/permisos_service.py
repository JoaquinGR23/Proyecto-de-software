from src.core.Repository.roles_repository import rol_tiene_permiso
from flask import session, flash, abort
from functools import wraps

def tiene_permiso(modulo: str, accion: str) -> bool: 
    """Verifica si el rol del usuario actual tiene permiso para realizar la acción en el módulo especificado. 
    Devuelve True si tiene permiso, False en caso contrario."""
    return rol_tiene_permiso(session.get('rol_id'), modulo, accion)


def es_admin() -> bool:
    """Verifica si el usuario actual es administrador (rol_id == 1). 
    Devuelve True si es admin, False en caso contrario."""
    return session.get('rol_id') == 1      

def permission_required(modulo: str, accion: str):
    """Decorador para proteger rutas que requieren permisos específicos.
    Si el usuario no tiene el permiso requerido, se aborta con un error 403."""
    def decorator(f):
        @wraps(f)
        def decorada(*args, **kwargs):
            if not tiene_permiso(modulo, accion):
                return abort(403)
            return f(*args, **kwargs)
        return decorada
    return decorator


def admin_permission_required(modulo: str, accion: str):
    """Decorador para proteger rutas que requieren permisos específicos o ser administrador.
    Si el usuario no tiene el permiso requerido y no es admin, se aborta con un error 403."""
    def decorator(f):
        @wraps(f)
        def decorada(*args, **kwargs):
            if not es_admin() and not tiene_permiso(modulo, accion):
                return abort(403)
            return f(*args, **kwargs)
        return decorada
    return decorator
