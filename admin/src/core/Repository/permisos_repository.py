from src.core.database import db
from src.core.models.permiso import Permiso

def crear_permiso(permiso: Permiso) -> Permiso:
    db.session.add(permiso)
    db.session.commit()
    return permiso

def listar_permisos():
    return db.session.query(Permiso).all()

# ESTA ES LA FUNCIÓN QUE CAMBIA:
def obtener_permiso_especifico(modulo: str, accion: str) -> Permiso | None:
    return db.session.query(Permiso).filter_by(modulo=modulo, accion=accion).first()

def actualizar_permiso(id: int, **campos) -> Permiso | None:
    permiso = db.session.query(Permiso).get(id)
    if permiso is None:
        return None
    
    for campo, valor in campos.items():
        setattr(permiso, campo, valor)
        
    db.session.commit()
    return permiso  