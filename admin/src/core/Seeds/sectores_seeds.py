from src.core.models.sectores import Sectores
from src.core.Repository.sectores_repository import crear_sector


def run():
    crear_sector(Sectores(id=1, nombre="Sector 1", descripcion="Sector de prueba", activo=True))
    crear_sector(Sectores(id=2, nombre="Sector 2", descripcion="Sector 2", activo=True))