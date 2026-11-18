from src.core.models.personal import Personal
from src.core.database import db
from src.core.models.entrega import Entrega
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.pedido import Pedido
from src.core.models.enums import EstadoPedido
from sqlalchemy import select, func, and_
from datetime import date
from src.core.models.tipo_menu import TipoMenu

def crear_entrega(entrega: Entrega) -> Entrega:
    """Añade una nueva entrega a la sesión sin hacer commit.

    La transacción debe ser gestionada por el llamador.
    """
    db.session.add(entrega)
    return entrega

def crear_detalle_entrega(detalle_entrega: DetalleEntrega) -> DetalleEntrega:
    """Añade un detalle de entrega a la sesión sin hacer commit.

    La transacción debe ser gestionada por el llamador.
    """
    db.session.add(detalle_entrega)
    return detalle_entrega

def listar_entregas():
    "Devuelve todas las entregas registradas sin filtros ni paginación."
    return db.session.scalars(select(Entrega)).unique().all()

def listar_entregas_con_filtros(fecha=None, tipo_comida=None, sector_id=None, page=1, per_page=25):
    """Lista entregas con filtros y paginación. Devuelve (entregas, total)."""
    stmt = select(Entrega).distinct()

    if fecha:
        stmt = stmt.where(func.date(Entrega.entregado_en) == fecha)

    if tipo_comida or sector_id:
        stmt = stmt.join(DetalleEntrega, DetalleEntrega.entrega_id == Entrega.id) \
                   .join(DetallePedido, DetallePedido.id == DetalleEntrega.detalle_pedido_id)
        if tipo_comida:
            stmt = stmt.where(DetallePedido.tipo_comida == tipo_comida)
        if sector_id:
            stmt = stmt.join(Pedido, Pedido.id == DetallePedido.pedido_id) \
                       .where(Pedido.sector_id == sector_id)

    # Total para paginación
    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.session.scalar(total_stmt)

    # Paginación manual segura
    offset_value = (page - 1) * per_page
    stmt = stmt.offset(offset_value).limit(per_page)

    entregas = db.session.scalars(stmt).unique().all()
    return entregas, total

def verificar_ya_entregado(detalle_pedido_id) -> bool:
    """Verifica si un detalle de pedido ya fue entregado."""
    # Si ya existe en la tabla detalle_entregas, significa que ya se retiró
    stmt = select(DetalleEntrega).where(DetalleEntrega.detalle_pedido_id == detalle_pedido_id)
    return db.session.scalar(stmt) is not None

def obtener_resumen_totales(fecha, tipo_comida=None, sector_id=None):
    """Obtiene un resumen de totales de autorizados y entregados para una fecha dada."""
    # 1. Consulta para contar autorizados agrupados por comida y menú
    stmt_aut = (
        select(DetallePedido.tipo_comida, TipoMenu.nombre, func.count(DetallePedido.id))
        .join(Pedido)
        .join(TipoMenu, TipoMenu.id == DetallePedido.tipo_menu_id)
        .where(
            Pedido.fecha == fecha,
            Pedido.estado == EstadoPedido.autorizado.value,
            DetallePedido.autorizado.is_(True),
        )
        .group_by(DetallePedido.tipo_comida, TipoMenu.nombre)
    )
    if tipo_comida:
        stmt_aut = stmt_aut.where(DetallePedido.tipo_comida == tipo_comida)
    if sector_id:
        stmt_aut = stmt_aut.where(Pedido.sector_id == sector_id)

    autorizados_db = db.session.execute(stmt_aut).all()

    # 2. Consulta para contar entregados reales agrupados por comida y menú
    stmt_ent = (
        select(DetallePedido.tipo_comida, TipoMenu.nombre, func.count(DetalleEntrega.id))
        .join(DetallePedido, DetallePedido.id == DetalleEntrega.detalle_pedido_id)
        .join(Pedido)
        .join(TipoMenu, TipoMenu.id == DetallePedido.tipo_menu_id)
        .where(Pedido.fecha == fecha)
        .group_by(DetallePedido.tipo_comida, TipoMenu.nombre)
    )
    if tipo_comida:
        stmt_ent = stmt_ent.where(DetallePedido.tipo_comida == tipo_comida)
    if sector_id:
        stmt_ent = stmt_ent.where(Pedido.sector_id == sector_id)

    entregados_db = db.session.execute(stmt_ent).all()

    # Mapeamos los resultados en un diccionario combinado fácil de leer
    # (Esto genera la salida exacta discriminada por menú que exige el enunciado)
    resumen_lista = []
    for comida, menu, total_aut in autorizados_db:
        # Buscamos cuántos se entregaron de este mismo grupo
        total_ent = next((ent[2] for ent in entregados_db if ent[0] == comida and ent[1] == menu), 0)
        resumen_lista.append({
            "comida": comida,
            "menu": menu,
            "total_autorizados": total_aut,
            "total_entregados": total_ent
        })

    return {
        "fecha": str(fecha),
        "filtros_aplicados": {
            "tipo_comida": tipo_comida if tipo_comida else "TODOS",
            "sector_id": sector_id if sector_id else "TODOS",
        },
        "reporte": resumen_lista
    }


def obtener_entrega_por_id(delivery_id) -> Entrega:
    """Obtiene una entrega por su ID. Devuelve None si no existe."""
    # Esta es la forma oficial y segura de buscar por ID en SQLAlchemy 2.0
    stmt = select(Entrega).where(Entrega.id == delivery_id)
    return db.session.scalar(stmt)

def buscar_autorizacion_hoy(person_id, tipo_comida) -> DetallePedido:
    """Busca si la persona tiene una vianda autorizada para la fecha actual.

    Requiere que el detalle esté autorizado y el pedido en estado autorizado.
    """
    hoy = date.today()
    stmt = (
        select(DetallePedido)
        .join(Pedido, Pedido.id == DetallePedido.pedido_id)
        .where(
            and_(
                Pedido.fecha == hoy,
                Pedido.estado == EstadoPedido.autorizado.value,
                DetallePedido.persona_id == person_id,
                DetallePedido.tipo_comida == tipo_comida,
                DetallePedido.autorizado.is_(True)
            )
        )
    )
    return db.session.scalar(stmt)

def obtener_detalles_pedido_por_ids(detalle_ids: list[int]) -> list[tuple[DetallePedido, Pedido, Personal]]:
    """Obtiene los detalles de pedido junto con su pedido y persona asociados."""
    stmt = (
        select(DetallePedido, Pedido, Personal)
        .join(Pedido, Pedido.id == DetallePedido.pedido_id)
        .join(Personal, Personal.id == DetallePedido.persona_id)
        .where(DetallePedido.id.in_(detalle_ids))
    )
    return db.session.execute(stmt).all()

def guardar_entrega_con_detalles(entregado_por: int, 
                                 detalle_pedido_ids: list[int],
                                 responsable_id: int | None = None,
                                 responsable_tercero: dict | None = None,
                                 ) -> Entrega:
    """Crea la entrega y sus detalles en una sola transacción.
    Si algo falla hace rollback y vuelve a lanzar la excepción.
    """
    try:
        tercero = responsable_tercero or {}
        entrega = Entrega(
            entregado_por=entregado_por, 
            responsable_id=responsable_id,
            responsable_dni=tercero.get("dni"),
            responsable_nombre=tercero.get("nombre"),
            responsable_apellido=tercero.get("apellido")
        )
        db.session.add(entrega)
        db.session.flush()
        for detalle_pedido_id in detalle_pedido_ids:
            db.session.add(DetalleEntrega(
                entrega_id=entrega.id,
                detalle_pedido_id=detalle_pedido_id
            ))
        db.session.commit()
        return entrega
    except Exception:
        db.session.rollback()
        raise