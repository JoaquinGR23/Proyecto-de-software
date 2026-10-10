from src.core.models.ajuste import Ajustes
from src.core.Repository.ajuste_repository import obtener_ajustes

from src.core.database import db

def run():
    if not obtener_ajustes():
        ajustes_iniciales = Ajustes()
        db.session.add(ajustes_iniciales)
        db.session.commit()
