from src.core.models.rol import Roles
from src.core.Repository.roles_repository import crear_rol

def run():
    """Crea roles iniciales si no existen en la base de datos."""
    nombres = [
        "Administrador",
        "Jefe de Servicio",
        "Servicio de Alimentación",
        "Sector Comedor",
    ]
    for nombre in nombres:
        # La función crear_rol se encarga internamente de verificar si existe y guardar
        crear_rol(Roles(nombre=nombre))