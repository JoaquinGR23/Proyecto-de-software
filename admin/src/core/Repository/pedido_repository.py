from src.core.database import db
from src.core.models.pedido import Pedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.personal import Personal
from src.core.models.sectores import Sectores
from src.core.models.tipo_menu import TipoMenu
from datetime import datetime, timezone, date
from sqlalchemy import func

def crear_pedido(pedido: Pedido) -> Pedido:
    db.session.add(pedido)
    db.session.commit()
    return pedido

def listar_pedidos():
    return db.session.query(Pedido).all()

def obtener_pedido(sector_id: int, fecha) -> Pedido | None:
    return db.session.query(Pedido).filter_by(sector_id=sector_id, fecha=fecha).first()

def actualizar_pedido(id: int, **campos) -> Pedido | None:
    pedido = db.session.query(Pedido).get(id)
    if pedido is None:
        return None
    for campo, valor in campos.items():
        setattr(pedido, campo, valor)
    db.session.commit()
    return pedido

def obtener_comidas_autorizadas(fecha=None, dni=None, nombre=None, sector_id=None, tipo_comida=None, person_id=None):
    # Si viene person_id, no exigimos otros filtros de búsqueda
    if not any([fecha, dni, nombre, sector_id, tipo_comida, person_id]):
        return False, "Debe especificar al menos un filtro de búsqueda.", []

    query = db.session.query(DetallePedido, Pedido, Personal, Sectores, TipoMenu)\
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)\
        .join(Personal, DetallePedido.persona_id == Personal.id)\
        .outerjoin(Sectores, Personal.sector_id == Sectores.id)\
        .join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)\
        .filter(DetallePedido.autorizado == True)\
        .filter(func.lower(Pedido.estado).in_(['autorizado', 'confirmado', 'aprobado']))

    # Filtro directo por persona_id si viene especificado
    if person_id:
        query = query.filter(Personal.id == person_id)

    if fecha:
        if isinstance(fecha, str):
            try:
                fecha = date.fromisoformat(fecha.strip())
            except ValueError:
                return False, "Formato de fecha inválido. Use YYYY-MM-DD.", []
        query = query.filter(Pedido.fecha == fecha)
        
    if dni:
        dni_clean = str(dni).strip()
        query = query.filter(Personal.dni == dni_clean)
        
    if nombre:
        filtro_nombre = f"%{nombre}%"
        query = query.filter(
            (Personal.nombre.ilike(filtro_nombre)) | (Personal.apellido.ilike(filtro_nombre))
        )
        
    if sector_id:
        query = query.filter(Pedido.sector_id == sector_id)
        
    if tipo_comida:
        query = query.filter(DetallePedido.tipo_comida.ilike(f"%{tipo_comida.strip()}%"))

    resultados = query.all()
    return True, None, resultados
def crear_pedido_con_detalles(pedido: Pedido, detalles: list) -> Pedido:
    try:
        db.session.add(pedido)
        db.session.flush()   # genera pedido.id sin cerrar la transacción
        for d in detalles:
            d.pedido_id = pedido.id
            db.session.add(d)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return pedido

def obtener_pedido_por_id(id: int) -> Pedido | None:
    return db.session.query(Pedido).get(id)

def reemplazar_detalles_de_pedido(pedido: Pedido, filas: list) -> Pedido:
    try:
        db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).delete()
        for f in filas:
            f.pedido_id = pedido.id
            db.session.add(f)
        pedido.updated_at = datetime.now(timezone.utc)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return pedido

def eliminar_pedido_con_detalles(pedido: Pedido) -> None:
    try:
        db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).delete()
        db.session.delete(pedido)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise    

def listar_pedidos_filtrados(sector_id: int, filtros: dict, pagina: int, por_pagina: int = 25):
    """Pedidos de un sector con filtros y paginación. Devuelve (pedidos, total)."""
    query = db.session.query(Pedido).filter(Pedido.sector_id == sector_id)

    if filtros.get("fecha_desde"):
        query = query.filter(Pedido.fecha >= filtros["fecha_desde"])
    if filtros.get("fecha_hasta"):
        query = query.filter(Pedido.fecha <= filtros["fecha_hasta"])
    if filtros.get("estado"):
        query = query.filter(Pedido.estado == filtros["estado"])

    # comida / menú son datos del detalle: se queda con los pedidos que tengan alguno que coincida
    if filtros.get("tipo_comida") or filtros.get("tipo_menu_id"):
        detalles = db.session.query(DetallePedido.pedido_id)
        if filtros.get("tipo_comida"):
            detalles = detalles.filter(DetallePedido.tipo_comida == filtros["tipo_comida"])
        if filtros.get("tipo_menu_id"):
            detalles = detalles.filter(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])
        query = query.filter(Pedido.id.in_(detalles))

    total = query.count()
    pedidos = (query.order_by(Pedido.fecha.desc())
                    .offset((pagina - 1) * por_pagina)
                    .limit(por_pagina)
                    .all())
    return pedidos, total


def totales_de_pedidos(pedido_ids: list, filtros: dict):
    """Cantidad de detalles por pedido, comida y tipo de menú."""
    query = (db.session.query(DetallePedido.pedido_id, DetallePedido.tipo_comida,
                              DetallePedido.tipo_menu_id, func.count())
                       .filter(DetallePedido.pedido_id.in_(pedido_ids)))
    if filtros.get("tipo_comida"):
        query = query.filter(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if filtros.get("tipo_menu_id"):
        query = query.filter(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])
    return query.group_by(DetallePedido.pedido_id, DetallePedido.tipo_comida,
                          DetallePedido.tipo_menu_id).all()
