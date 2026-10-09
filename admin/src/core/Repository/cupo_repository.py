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


def obtener_cupo_por_id(id: int) -> Cupo | None:
    return db.session.query(Cupo).get(id)


def listar_cupos_busqueda(filtros: dict, pagina_actual: int = 1, por_pagina: int = 25) -> tuple[list[Cupo], int]:
    from src.core.models.sectores import Sectores
    from sqlalchemy import asc, desc

    query = db.session.query(Cupo).join(Cupo.sector)

    if filtros.get('sector_id'):
        query = query.filter(Cupo.sector_id == int(filtros['sector_id']))

    if filtros.get('tipo_comida'):
        query = query.filter(Cupo.tipo_comida == filtros['tipo_comida'])

    sort_by = filtros.get('sort', 'sector')
    order = filtros.get('order', 'asc')

    if sort_by == 'sector':
        col = Sectores.nombre
    else:
        col = Cupo.created_at

    if order == 'desc':
        query = query.order_by(desc(col))
    else:
        query = query.order_by(asc(col))

    total = query.count()
    offset = (pagina_actual - 1) * por_pagina
    cupos = query.limit(por_pagina).offset(offset).all()

    return cupos, total


def eliminar_cupo(id: int) -> bool:
    cupo = db.session.query(Cupo).get(id)
    if cupo is None:
        return False
    db.session.delete(cupo)
    db.session.commit()
    return True