"""Acceso a datos de las solicitudes (detalles) de cada pedido."""

from src.core.database import db
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.personal import Personal

def crear_detalle(detalle: DetallePedido) -> DetallePedido:
    """Crea un nuevo detalle de pedido en la base de datos."""
    db.session.add(detalle)
    db.session.commit()
    return detalle

def listar_detalles_de_pedido(pedido_id: int):
    """Lista todos los detalles de un pedido específico."""
    return db.session.query(DetallePedido).filter_by(pedido_id=pedido_id).all()

def actualizar_detalle(id: int, **campos) -> DetallePedido | None:
    """Actualiza un detalle de pedido existente en la base de datos."""
    detalle = db.session.query(DetallePedido).get(id)
    if detalle is None:
        return None
    for campo, valor in campos.items():
        setattr(detalle, campo, valor)
    db.session.commit()
    return detalle


def listar_detalles_con_persona(pedido_id: int):
    """Lista todos los detalles de un pedido específico junto con la información del personal asociado."""
    
    return (
        db.session.query(DetallePedido, Personal)
        .join(Personal, DetallePedido.persona_id == Personal.id)
        .filter(DetallePedido.pedido_id == pedido_id)
        .all()
    )