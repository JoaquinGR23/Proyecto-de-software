from src.core.database import db
from src.core.models.permiso import Permiso

def crear_permiso(permiso: Permiso) -> Permiso:
    """Crea un nuevo permiso en la base de datos."""
    db.session.add(permiso)
    db.session.commit()
    return permiso

def listar_permisos():
    """Lista todos los permisos en la base de datos."""
    return db.session.query(Permiso).all()

def obtener_permiso_especifico(modulo: str, accion: str) -> Permiso | None:
    """Obtiene un permiso específico por módulo y acción."""
    return db.session.query(Permiso).filter_by(modulo=modulo, accion=accion).first()

def actualizar_permiso(id: int, **campos) -> Permiso | None:
    """Actualiza un permiso existente en la base de datos."""
    permiso = db.session.query(Permiso).get(id)
    if permiso is None:
        return None
    
    for campo, valor in campos.items():
        setattr(permiso, campo, valor)
        
    db.session.commit()
    return permiso  