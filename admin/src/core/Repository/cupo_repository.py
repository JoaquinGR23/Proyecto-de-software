from src.core.database import db
from src.core.models.cupo import Cupo

def crear_cupo(cupo: Cupo) -> Cupo:
    db.session.add(cupo)
    db.session.commit()
    return cupo

def listar_cupos():
    return db.session.query(Cupo).all()

def obtener_cupo(sector_id: int, tipo_comida: str) -> Cupo | None:
    return db.session.query(Cupo).filter_by(sector_id=sector_id, tipo_comida=tipo_comida).first()

def actualizar_cupo(id: int, **campos) -> Cupo | None:
    cupo = db.session.query(Cupo).get(id)
    if cupo is None:
        return None
    for campo, valor in campos.items():
        setattr(cupo, campo, valor)
    db.session.commit()
    return cupo