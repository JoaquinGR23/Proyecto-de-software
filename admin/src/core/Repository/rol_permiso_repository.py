from src.core.database import db
from src.core.models.rol_permiso import RolPermiso

def asignar_permiso(rol_id: int, permiso_id: int) -> RolPermiso:
    existente = obtener_asignacion(rol_id, permiso_id)
    if existente:
        return existente
    relacion = RolPermiso(rol_id=rol_id, permiso_id=permiso_id)
    db.session.add(relacion)
    db.session.commit()
    return relacion

def obtener_asignacion(rol_id: int, permiso_id: int) -> RolPermiso | None:
    return db.session.query(RolPermiso).filter_by(rol_id=rol_id, permiso_id=permiso_id).first()

def listar_permisos_de_rol(rol_id: int):
    return db.session.query(RolPermiso).filter_by(rol_id=rol_id).all()

def quitar_permiso(rol_id: int, permiso_id: int) -> bool:
    relacion = obtener_asignacion(rol_id, permiso_id)
    if relacion is None:
        return False
    db.session.delete(relacion)
    db.session.commit()
    return True