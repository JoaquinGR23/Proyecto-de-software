from src.core.database import db
from src.core.models.pedido import Pedido
from datetime import datetime, timezone
from src.core.models.detalle_pedido import DetallePedido
from sqlalchemy import func

def crear_pedido(pedido: Pedido) -> Pedido:
    db.session.add(pedido)
    db.session.commit()
    return pedido

def listar_pedidos():
    return db.session.query(Pedido).all()

def obtener_pedido(sector_id: int, fecha) -> Pedido | None:
    return db.session.query(Pedido).filter_by(sector_id=sector_id, fecha=fecha).first()

def actualizar_pedido(id: int, **campos) -> Pedido | None:
    pedido = db.session.query(Pedido).get(id)
    if pedido is None:
        return None
    for campo, valor in campos.items():
        setattr(pedido, campo, valor)
    db.session.commit()
    return pedido

def crear_pedido_con_detalles(pedido: Pedido, detalles: list) -> Pedido:
    try:
        db.session.add(pedido)
        db.session.flush()   # genera pedido.id sin cerrar la transacción
        for d in detalles:
            d.pedido_id = pedido.id
            db.session.add(d)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return pedido

def obtener_pedido_por_id(id: int) -> Pedido | None:
    return db.session.query(Pedido).get(id)

def reemplazar_detalles_de_pedido(pedido: Pedido, filas: list) -> Pedido:
    try:
        db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).delete()
        for f in filas:
            f.pedido_id = pedido.id
            db.session.add(f)
        pedido.updated_at = datetime.now(timezone.utc)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return pedido

def eliminar_pedido_con_detalles(pedido: Pedido) -> None:
    try:
        db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).delete()
        db.session.delete(pedido)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise    

def listar_pedidos_filtrados(sector_id: int, filtros: dict, pagina: int, por_pagina: int = 25):
    """Pedidos de un sector con filtros y paginación. Devuelve (pedidos, total)."""
    query = db.session.query(Pedido).filter(Pedido.sector_id == sector_id)

    if filtros.get("fecha_desde"):
        query = query.filter(Pedido.fecha >= filtros["fecha_desde"])
    if filtros.get("fecha_hasta"):
        query = query.filter(Pedido.fecha <= filtros["fecha_hasta"])
    if filtros.get("estado"):
        query = query.filter(Pedido.estado == filtros["estado"])

    # comida / menú son datos del detalle: se queda con los pedidos que tengan alguno que coincida
    if filtros.get("tipo_comida") or filtros.get("tipo_menu_id"):
        detalles = db.session.query(DetallePedido.pedido_id)
        if filtros.get("tipo_comida"):
            detalles = detalles.filter(DetallePedido.tipo_comida == filtros["tipo_comida"])
        if filtros.get("tipo_menu_id"):
            detalles = detalles.filter(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])
        query = query.filter(Pedido.id.in_(detalles))

    total = query.count()
    pedidos = (query.order_by(Pedido.fecha.desc())
                    .offset((pagina - 1) * por_pagina)
                    .limit(por_pagina)
                    .all())
    return pedidos, total


def totales_de_pedidos(pedido_ids: list, filtros: dict):
    """Cantidad de detalles por pedido, comida y tipo de menú."""
    query = (db.session.query(DetallePedido.pedido_id, DetallePedido.tipo_comida,
                              DetallePedido.tipo_menu_id, func.count())
                       .filter(DetallePedido.pedido_id.in_(pedido_ids)))
    if filtros.get("tipo_comida"):
        query = query.filter(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if filtros.get("tipo_menu_id"):
        query = query.filter(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])
    return query.group_by(DetallePedido.pedido_id, DetallePedido.tipo_comida,
                          DetallePedido.tipo_menu_id).all()