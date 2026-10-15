from src.core.models.personal import Personal
from src.core.Repository.personal_repository import crear_personal, obtener_personal_por_dni

def run():
    """Crea personal inicial si no existe ya en la base de datos."""
    personas = [
        {"dni": "30111222", "nombre": "Ana", "apellido": "Gómez", "tipo_personal_id": 2, "sector_id": 1, "tipo_menu_id": 1},
        {"dni": "30333444", "nombre": "Luis", "apellido": "Pérez", "tipo_personal_id": 1, "sector_id": None, "tipo_menu_id": 2},
        {"dni": "30555666", "nombre": "Marta", "apellido": "Ruiz", "tipo_personal_id": 2, "sector_id": 1, "tipo_menu_id": 3},
        {"dni": "30777888", "nombre": "Carlos", "apellido": "Fernández", "tipo_personal_id": 1, "sector_id": None, "tipo_menu_id": 1},
        {"dni": "30999000", "nombre": "Lucía", "apellido": "Martínez", "tipo_personal_id": 2, "sector_id": 1, "tipo_menu_id": 2},
    ]

    for p in personas:
        if not obtener_personal_por_dni(p["dni"]):
            crear_personal(Personal(**p, activo=True))