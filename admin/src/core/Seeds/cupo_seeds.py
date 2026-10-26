from src.core.models.cupo import Cupo
from src.core.Repository.cupo_repository import crear_cupo, obtener_cupo

def run():
    """Crea cupos iniciales para el sector 1 si no existen."""
    cupos = [
        {"sector_id": 1, "tipo_comida": "desayuno", "cantidad": 15},
        {"sector_id": 1, "tipo_comida": "almuerzo", "cantidad": 10},
        {"sector_id": 1, "tipo_comida": "merienda", "cantidad": 15},
        {"sector_id": 1, "tipo_comida": "cena", "cantidad": 10},
    ]
    for c in cupos:
        if not obtener_cupo(c["sector_id"], c["tipo_comida"]):
            crear_cupo(Cupo(**c))