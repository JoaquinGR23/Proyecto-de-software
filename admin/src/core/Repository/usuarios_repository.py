from src.core.database import db
from src.core.models.usuarios import Usuarios


def crear_usuario(usuario: Usuarios) -> Usuarios:
    db.session.add(usuario)
    db.session.commit()
    return usuario


def listar_usuarios():
    usuarios = db.session.query(Usuarios).all()
    return usuarios


def actualizar_usuario(id: int, **campos) -> Usuarios | None:
    usuario = db.session.query(Usuarios).get(id)
    if usuario is None:
        return None

    for campo, valor in campos.items():
        setattr(usuario, campo, valor)

    db.session.commit()
    return usuario

def autenticar_usuario(email: str, contrasena: str) -> Usuarios | None:
    usuario = db.session.query(Usuarios).filter_by(email=email, contrasena_hash=contrasena).first()
    return usuario

def cambiar_rol_de_usuario(user_id: int, nuevo_rol_id: int) -> Usuarios | None:
    usuario = db.session.query(Usuarios).get(user_id)
    if usuario is None:
        return None

    usuario.rol_id = nuevo_rol_id
    db.session.commit()
    return usuario

