from src.core.models.ajuste import Ajustes
from src.core.Repository.ajuste_repository import obtener_ajustes

from src.core.database import db

def run():
    """Crea un registro de ajustes iniciales (id=1) si no existe en la base de datos."""
    if not obtener_ajustes():
        ajustes_iniciales = Ajustes(id=1)
        db.session.add(ajustes_iniciales)
        db.session.commit()
