from src.core.database import db
from src.core.models.usuarios import Usuarios
from src.core.bcrypt import bcrypt
from src.core.repository.usuarios_repository import existe_usuario

def autenticar_usuario(email: str, contrasena: str) -> Usuarios | None:
    usuario = existe_usuario(email)
    if usuario and bcrypt.check_password_hash(usuario.contrasena_hash, contrasena):
        return usuario
    return None

def desloguear_usuario(session):
    session.pop('user_id', None)
    session.pop('nombre_completo', None)
    session.pop('rol_nombre', None)
    session.pop('iniciales', None)
    session.clear()


    