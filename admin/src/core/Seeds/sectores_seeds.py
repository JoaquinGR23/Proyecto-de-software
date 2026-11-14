from src.core.models.sectores import Sectores
from src.core.Repository.sectores_repository import crear_sector, obtener_sector_por_nombre

SECTORES_PRUEBA = [
       ("Sector 1", "Sector de prueba"),
       ("Sector 2", "Segundo sector de prueba"),
       ("Residentes", "Almuerzos de residentes generados por el Servicio de Alimentación"),
]


def run():
    """Carga los sectores de prueba que todavía no existan.

    Se crean en orden y sin id manual: quedan con id 1 y 2 (otros seeds usan
    esos ids) y la secuencia de PostgreSQL queda bien. "Residentes" va al
    final (id 3): agrupa los almuerzos de residentes que genera el Servicio
    de Alimentación, por eso no tiene Jefes de Servicio ni cupos.
    """
    for nombre, descripcion in SECTORES_PRUEBA:
        if not obtener_sector_por_nombre(nombre):
            crear_sector(Sectores(nombre=nombre, descripcion=descripcion, activo=True))
