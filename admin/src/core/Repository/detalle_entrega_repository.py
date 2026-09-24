from src.core.database import db
from src.core.models.detalle_entrega import DetalleEntrega

def crear_detalle_entrega(detalle: DetalleEntrega) -> DetalleEntrega:
    db.session.add(detalle)
    db.session.commit()
    return detalle

def ya_entregado(detalle_pedido_id: int) -> bool:
    return db.session.query(DetalleEntrega).filter_by(detalle_pedido_id=detalle_pedido_id).first() is not None