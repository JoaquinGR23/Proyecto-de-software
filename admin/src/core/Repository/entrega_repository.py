from src.core.database import db
from src.core.models.entrega import Entrega

def crear_entrega(entrega: Entrega) -> Entrega:
    """Crea una nueva entrega en la base de datos."""
    db.session.add(entrega)
    db.session.commit()
    return entrega

def listar_entregas():
    """Lista todas las entregas en la base de datos."""
    return db.session.query(Entrega).all()