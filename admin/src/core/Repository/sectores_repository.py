from src.core.database import db
from src.core.models.sectores import Sectores


def crear_sector(sector: Sectores) -> Sectores:
    db.session.add(sector)
    db.session.commit()
    return sector


def listar_sectores():
    return db.session.query(Sectores).all()


def actualizar_sector(id: int, **campos) -> Sectores | None:
    sector = db.session.query(Sectores).get(id)
    if sector is None:
        return None

    for campo, valor in campos.items():
        setattr(sector, campo, valor)

    db.session.commit()
    return sector


def obtener_sector_por_id(id: int) -> Sectores | None:
    return db.session.query(Sectores).get(id)