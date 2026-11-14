from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.Repository.entrega_repository import listar_entregas
from src.core.Repository.detalle_entrega_repository import crear_detalle_entrega, ya_entregado
from src.core.database import db

def run():
    """El detalle inicial ya se crea junto con entrega_seeds.py para no agotar las viandas pendientes."""
    pass
