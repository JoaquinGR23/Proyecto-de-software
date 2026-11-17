from src.core.database import db
from src.core.models.detalle_entrega import DetalleEntrega

def crear_detalle_entrega(detalle: DetalleEntrega) -> DetalleEntrega:
    """Crea un nuevo detalle de entrega en la base de datos."""
    db.session.add(detalle)
    db.session.commit()
    return detalle

def ya_entregado(detalle_pedido_id: int) -> bool:
    """Verifica si un detalle de pedido ya tiene un registro de entrega asociado."""
    return db.session.query(DetalleEntrega).filter_by(detalle_pedido_id=detalle_pedido_id).first() is not None

def obtener_detalles_entregados_ids(detalle_ids: list[int]) -> set[int]:
    if not detalle_ids:
        return set()
    filas = (
        db.session.query(DetalleEntrega.detalle_pedido_id)
        .filter(DetalleEntrega.detalle_pedido_id.in_(detalle_ids))
        .all()
    )
    return {fila[0] for fila in filas}