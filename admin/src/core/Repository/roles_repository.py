from src.core.database import db
from src.core.models.rol import Roles


def crear_rol(rol: Roles) -> Roles:
    db.session.add(rol)
    db.session.commit()
    return rol


def listar_roles():
    return db.session.query(Roles).all()


def actualizar_rol(id: int, **campos) -> Roles | None:
    rol = db.session.query(Roles).get(id)
    if rol is None:
        return None

    for campo, valor in campos.items():
        setattr(rol, campo, valor)

    db.session.commit()
    return rol

def rol_tiene_permiso(rol_id: int, modulo: str, accion: str) -> bool:
    rol = db.session.query(Roles).get(rol_id)
    return any(p.modulo == modulo and p.accion == accion for p in rol.permisos)

def obtener_rol_por_id(id: int) -> Roles | None:
    return db.session.query(Roles).get(id)