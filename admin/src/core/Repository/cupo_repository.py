from src.core.database import db
from src.core.models.cupo import Cupo


def _confirmar():
    """Confirma la transacción; si falla, hace rollback y vuelve a lanzar el error."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    
def crear_cupo(cupo: Cupo) -> Cupo:
    """Crea un nuevo cupo en la base de datos."""
    db.session.add(cupo)
    _confirmar()
    return cupo

def listar_cupos():
    """Lista todos los cupos en la base de datos."""
    return db.session.query(Cupo).all()

def obtener_cupo(sector_id: int, tipo_comida: str) -> Cupo | None:
    """Obtiene un cupo por sector y tipo de comida."""
    return db.session.query(Cupo).filter_by(sector_id=sector_id, tipo_comida=tipo_comida).first()

def actualizar_cupo(id: int, **campos) -> Cupo | None:
    """Actualiza un cupo existente en la base de datos."""
    cupo = db.session.query(Cupo).get(id)
    if cupo is None:
        return None
    for campo, valor in campos.items():
        setattr(cupo, campo, valor)
    _confirmar()
    return cupo


def obtener_cupo_por_id(id: int) -> Cupo | None:
    """Obtiene un cupo por su ID."""
    return db.session.query(Cupo).get(id)


def listar_cupos_busqueda(filtros: dict, pagina_actual: int = 1, por_pagina: int = 25) -> tuple[list[Cupo], int]:
    """Lista cupos con opciones de filtrado, ordenamiento y paginación."""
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
    """Elimina un cupo de la base de datos por su ID."""
    cupo = db.session.query(Cupo).get(id)
    if cupo is None:
        return False
    db.session.delete(cupo)
    _confirmar()
    return True

def cupo_tiene_pedidos(sector_id: int, tipo_comida: str) -> bool:
    """Devuelve True si existe al menos un pedido registrado para ese sector y tipo de comida."""
    from src.core.models.pedido import Pedido
    from src.core.models.detalle_pedido import DetallePedido

    existe = (
        db.session.query(DetallePedido.id)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
        .filter(
            Pedido.sector_id == sector_id,
            DetallePedido.tipo_comida == tipo_comida,
        )
        .first()
    )
    return existe is not None
