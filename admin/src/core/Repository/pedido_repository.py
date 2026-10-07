from src.core.database import db
from src.core.models.pedido import Pedido
from datetime import datetime, timezone
from src.core.models.detalle_pedido import DetallePedido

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