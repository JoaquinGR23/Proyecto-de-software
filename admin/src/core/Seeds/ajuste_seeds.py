from src.core.models.ajuste import Ajustes
from src.core.Repository.ajuste_repository import obtener_ajustes

from src.core.database import db

def run():
    """Crea un registro de ajustes iniciales si no existe ninguno en la base de datos."""
    if not obtener_ajustes():
        ajustes_iniciales = Ajustes()
        db.session.add(ajustes_iniciales)
        db.session.commit()
