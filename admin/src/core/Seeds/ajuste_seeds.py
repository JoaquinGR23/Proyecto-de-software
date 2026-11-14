from src.core.models.ajuste import Ajustes
from src.core.Repository.ajuste_repository import obtener_ajustes

from src.core.database import db

def run():
    """Crea un registro de ajustes iniciales (id=1) si no existe en la base de datos."""
    from datetime import time
    if not obtener_ajustes():
        # TODO confirmar con el ayudante los horarios salvo corte
        ajustes_iniciales = Ajustes(
            id=1,
            desayuno_inicio=time(7,0),
            desayuno_fin=time(9,0),
            almuerzo_inicio=time(12,0),
            almuerzo_fin=time(14,0),
            merienda_inicio=time(16,0),
            merienda_fin=time(17,30),
            cena_inicio=time(20,0),
            cena_fin=time(21,30),
            horario_corte=time(18,0)
        )
        db.session.add(ajustes_iniciales)
        db.session.commit()
