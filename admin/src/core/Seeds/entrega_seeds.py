from datetime import date
from sqlalchemy import select
from src.core.models.entrega import Entrega
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.pedido import Pedido
from src.core.models.enums import TipoComida
from src.core.Repository import entrega_repository
from src.core.Repository.personal_repository import obtener_personal_por_dni
from src.core.database import db

def run():
    if entrega_repository.listar_entregas():
        return

    ana = obtener_personal_por_dni("30111222")
    if not ana:
        return

    # Buscar específicamente el DESAYUNO autorizado de hoy de Ana
    stmt = (
        select(DetallePedido)
        .join(Pedido, Pedido.id == DetallePedido.pedido_id)
        .where(
            Pedido.fecha == date.today(),
            DetallePedido.persona_id == ana.id,
            DetallePedido.tipo_comida == TipoComida.desayuno.value,
            DetallePedido.autorizado == True,
        )
    )
    detalle_desayuno_ana = db.session.scalar(stmt)
    if not detalle_desayuno_ana:
        return

    nueva_entrega = Entrega(
        entregado_por=1,
        responsable_id=ana.id
    )
    entrega_guardada = entrega_repository.crear_entrega(nueva_entrega)
    db.session.flush()

    db.session.add(DetalleEntrega(
        entrega_id=entrega_guardada.id,
        detalle_pedido_id=detalle_desayuno_ana.id
    ))
    db.session.commit()

    print("Semilla de entregas y detalle_entregas cargada exitosamente con tu modelo real.")
