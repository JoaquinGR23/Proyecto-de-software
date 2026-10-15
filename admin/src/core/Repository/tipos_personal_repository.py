from src.core.database import db
from src.core.models.tipo_personal import TipoPersonal

def crear_tipo_personal(tipo: TipoPersonal) -> TipoPersonal:
    """Crea un nuevo tipo de personal en la base de datos."""
    db.session.add(tipo)
    db.session.commit()
    return tipo

def listar_tipos_personal():
    """Lista todos los tipos de personal en la base de datos."""
    return db.session.query(TipoPersonal).all()

def obtener_tipo_personal_por_nombre(nombre: str) -> TipoPersonal | None:
    """Obtiene un tipo de personal específico por nombre."""
    return db.session.query(TipoPersonal).filter_by(nombre=nombre).first()

def actualizar_tipo_personal(id: int, **campos) -> TipoPersonal | None:
    """Actualiza un tipo de personal existente en la base de datos."""
    tipo = db.session.query(TipoPersonal).get(id)
    if tipo is None:
        return None
    
    for campo, valor in campos.items():
        setattr(tipo, campo, valor)
        
    db.session.commit()
    return tipo