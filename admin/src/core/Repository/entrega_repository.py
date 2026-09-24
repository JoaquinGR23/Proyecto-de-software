from src.core.database import db
from src.core.models.entrega import Entrega

def crear_entrega(entrega: Entrega) -> Entrega:
    db.session.add(entrega)
    db.session.commit()
    return entrega

def listar_entregas():
    return db.session.query(Entrega).all()