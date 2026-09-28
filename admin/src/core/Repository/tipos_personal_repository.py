from src.core.database import db
from src.core.models.tipo_personal import TipoPersonal

def crear_tipo_personal(tipo: TipoPersonal) -> TipoPersonal:
    db.session.add(tipo)
    db.session.commit()
    return tipo

def listar_tipos_personal():
    return db.session.query(TipoPersonal).all()

def obtener_tipo_personal_por_nombre(nombre: str) -> TipoPersonal | None:
    return db.session.query(TipoPersonal).filter_by(nombre=nombre).first()

def actualizar_tipo_personal(id: int, **campos) -> TipoPersonal | None:
    tipo = db.session.query(TipoPersonal).get(id)
    if tipo is None:
        return None
    
    for campo, valor in campos.items():
        setattr(tipo, campo, valor)
        
    db.session.commit()
    return tipo