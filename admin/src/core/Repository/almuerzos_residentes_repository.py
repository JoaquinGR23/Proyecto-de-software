
from datetime import datetime, timezone

from src.core.database import db
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import EstadoPedido, TipoComida
from src.core.models.pedido import Pedido
from src.core.models.personal import Personal


def listar_residentes_activos(tipo_personal_id: int) -> list:
    """Devuelve el personal activo del tipo indicado (Residente), ordenado por apellido y nombre."""
    return (
        db.session.query(Personal)
        .filter(Personal.tipo_personal_id == tipo_personal_id, Personal.activo.is_(True))
        .order_by(Personal.apellido, Personal.nombre)
        .all()
    )


def personas_con_almuerzo_en_pedido(pedido_id: int) -> set:
    """Devuelve los ids de las personas que ya tienen almuerzo cargado en el pedido."""
    filas = (
        db.session.query(DetallePedido.persona_id)
        .filter(
            DetallePedido.pedido_id == pedido_id,
            DetallePedido.tipo_comida == TipoComida.almuerzo.value,
        )
        .all()
    )
    return {persona_id for (persona_id,) in filas}


def guardar_almuerzos(sector_id: int, usuario_id: int, lotes: list) -> None:
    """Guarda en una sola transacción los almuerzos de todas las fechas.

    Recibe una lista de tuplas (fecha, pedido, detalles). Si el pedido de esa
    fecha ya existe solo se le agregan los detalles nuevos; si no, se crea ya
    autorizado. Registra el usuario y el momento de la operación. Si algo
    falla no se guarda nada.
    """
    ahora = datetime.now(timezone.utc)
    try:
        for fecha, pedido, detalles in lotes:
            if not detalles:
                continue
            if pedido is None:
                pedido = Pedido(
                    sector_id=sector_id,
                    fecha=fecha,
                    estado=EstadoPedido.autorizado.value,
                    creado_por=usuario_id,
                )
                db.session.add(pedido)
            pedido.estado = EstadoPedido.autorizado.value
            pedido.revisado_por = usuario_id
            pedido.revisado_en = ahora
            pedido.updated_at = ahora  # invalida lecturas previas (control de concurrencia)
            db.session.flush()  # genera pedido.id sin cerrar la transacción
            for detalle in detalles:
                detalle.pedido_id = pedido.id
                db.session.add(detalle)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise