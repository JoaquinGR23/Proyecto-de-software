from src.core.database import db
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.personal import Personal

def crear_detalle(detalle: DetallePedido) -> DetallePedido:
    db.session.add(detalle)
    db.session.commit()
    return detalle

def listar_detalles_de_pedido(pedido_id: int):
    return db.session.query(DetallePedido).filter_by(pedido_id=pedido_id).all()

def actualizar_detalle(id: int, **campos) -> DetallePedido | None:
    detalle = db.session.query(DetallePedido).get(id)
    if detalle is None:
        return None
    for campo, valor in campos.items():
        setattr(detalle, campo, valor)
    db.session.commit()
    return detalle


def listar_detalles_con_persona(pedido_id: int):
    
    return (
        db.session.query(DetallePedido, Personal)
        .join(Personal, DetallePedido.persona_id == Personal.id)
        .filter(DetallePedido.pedido_id == pedido_id)
        .all()
    )