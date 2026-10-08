from src.core.database import db
from src.core.models.personal import Personal

def crear_personal(persona: Personal) -> Personal:
    db.session.add(persona)
    db.session.commit()
    return persona

def listar_personal():
    return db.session.query(Personal).all()

def obtener_personal_por_dni(dni: str) -> Personal | None:
    return db.session.query(Personal).filter_by(dni=dni).first()

def actualizar_personal(id: int, **campos) -> Personal | None:
    persona = db.session.query(Personal).get(id)
    if persona is None:
        return None
    for campo, valor in campos.items():
        setattr(persona, campo, valor)
    db.session.commit()
    return persona

def obtener_personal_por_id(id: int) -> Personal | None:
    return db.session.query(Personal).get(id)