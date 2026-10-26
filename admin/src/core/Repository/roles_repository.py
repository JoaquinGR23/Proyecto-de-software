from src.core.database import db
from src.core.models.rol import Roles


def crear_rol(rol: Roles) -> Roles:
    """Crea un nuevo rol en la base de datos."""
    db.session.add(rol)
    db.session.commit()
    return rol


def listar_roles():
    """Lista todos los roles existentes en la base de datos."""
    return db.session.query(Roles).all()


def actualizar_rol(id: int, **campos) -> Roles | None:
    """Actualiza los campos de un rol existente en la base de datos."""
    rol = db.session.query(Roles).get(id)
    if rol is None:
        return None

    for campo, valor in campos.items():
        setattr(rol, campo, valor)

    db.session.commit()
    return rol

def rol_tiene_permiso(rol_id: int, modulo: str, accion: str) -> bool:
    """Verifica si un rol tiene un permiso específico en la base de datos."""
    rol = db.session.query(Roles).get(rol_id)
    return any(p.modulo == modulo and p.accion == accion for p in rol.permisos)

def obtener_rol_por_id(id: int) -> Roles | None:
    """Obtiene un rol por su ID."""
    return db.session.query(Roles).get(id)