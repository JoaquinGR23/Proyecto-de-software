from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.Repository.entrega_repository import listar_entregas
from src.core.Repository.detalle_entrega_repository import crear_detalle_entrega, ya_entregado
from src.core.database import db

def run():
    """Crea un detalle de entrega para cada detalle de pedido autorizado que aún no haya sido entregado."""
    entregas = listar_entregas()
    if not entregas:
        return
    entrega = entregas[0]

    autorizados = db.session.query(DetallePedido).filter_by(autorizado=True).all()
    for detalle in autorizados:
        if not ya_entregado(detalle.id):
            crear_detalle_entrega(DetalleEntrega(
                entrega_id=entrega.id,
                detalle_pedido_id=detalle.id,
            ))