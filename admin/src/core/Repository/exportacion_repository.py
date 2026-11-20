from sqlalchemy import func, select

from src.core.database import db
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import EstadoPedido
from src.core.models.pedido import Pedido
from src.core.models.personal import Personal
from src.core.models.sectores import Sectores
from src.core.models.tipo_menu import TipoMenu

COMIDAS = ("desayuno", "almuerzo", "merienda", "cena")


def comidas_autorizadas_por_persona(filtros: dict) -> list:
    """Cuenta las comidas autorizadas de cada persona en el rango de fechas.

    Devuelve una fila por persona, sector y tipo de menú, con la cantidad de
    desayunos, almuerzos, meriendas y cenas autorizadas. El sector sale del
    pedido (no de la ficha de la persona): así los residentes aparecen en el
    sector Residentes. Solo cuenta comidas autorizadas de pedidos autorizados.

    Filtros: fecha_desde, fecha_hasta, dni, nombre, sector_id, tipo_comida,
    tipo_menu_id, condicion y solo_pendientes (True: solo las comidas todavía no entregadas).
    """
    columnas_comida = [
        func.count().filter(DetallePedido.tipo_comida == comida).label(comida)
        for comida in COMIDAS
    ]
    consulta = (
        select(
            Personal.id.label("persona_id"),
            Personal.apellido,
            Personal.nombre,
            Personal.dni,
            Sectores.nombre.label("sector"),
            TipoMenu.nombre.label("tipo_menu"),
            *columnas_comida,
        )
        .select_from(DetallePedido)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
        .join(Personal, DetallePedido.persona_id == Personal.id)
        .join(Sectores, Pedido.sector_id == Sectores.id)
        .join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)
        .where(DetallePedido.autorizado.is_(True))
        .where(Pedido.estado == EstadoPedido.autorizado.value)
        .where(Pedido.fecha >= filtros["fecha_desde"])
        .where(Pedido.fecha <= filtros["fecha_hasta"])
    )
    if filtros.get("solo_pendientes"):
        consulta = consulta.outerjoin(
            DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id
        ).where(DetalleEntrega.id.is_(None))
    if filtros.get("dni"):
        consulta = consulta.where(Personal.dni == filtros["dni"])
    if filtros.get("nombre"):
        patron = f"%{filtros['nombre']}%"
        consulta = consulta.where(Personal.nombre.ilike(patron) | Personal.apellido.ilike(patron))
    if filtros.get("sector_id"):
        consulta = consulta.where(Pedido.sector_id == filtros["sector_id"])
    if filtros.get("tipo_comida"):
        consulta = consulta.where(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if filtros.get("tipo_menu_id"):
        consulta = consulta.where(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])
    if filtros.get("condicion"):
        consulta = consulta.where(DetallePedido.condicion.ilike(filtros["condicion"]))

    consulta = consulta.group_by(
        Personal.id, Personal.apellido, Personal.nombre, Personal.dni, Sectores.nombre, TipoMenu.nombre
    ).order_by(Personal.apellido, Personal.nombre, Personal.id, Sectores.nombre, TipoMenu.nombre)
    return [dict(fila._mapping) for fila in db.session.execute(consulta)]