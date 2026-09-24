from datetime import date
from src.core.models.pedido import Pedido
from src.core.Repository.pedido_repository import crear_pedido, obtener_pedido

def run():
    if not obtener_pedido(sector_id=1, fecha=date.today()):
        crear_pedido(Pedido(
            sector_id=1,
            fecha=date.today(),
            estado="confirmado",
            creado_por=1,  # usuario id 1, seed de usuarios_seeds
        ))