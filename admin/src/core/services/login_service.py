from src.core.database import db
from src.core.models.usuarios import Usuarios
from src.core.bcrypt import bcrypt
from src.core.Repository.usuarios_repository import existe_usuario

def autenticar_usuario(email: str, contrasena: str) -> Usuarios | None:
    """Autentica un usuario por email y contraseña. Devuelve el usuario si la autenticación es exitosa, o None si falla."""
    if not email or not contrasena:
        return None
    usuario = existe_usuario(email)
    if usuario and bcrypt.check_password_hash(usuario.contrasena_hash, contrasena):
        return usuario
    return None

def desloguear_usuario(session):
    """Desloguea al usuario eliminando la información de sesión."""
    session.pop('user_id', None)
    session.pop('nombre_completo', None)
    session.pop('rol_nombre', None)
    session.pop('iniciales', None)
    session.clear()


    