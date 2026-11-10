from src.core.database import db
from src.core.models.pedido import Pedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.personal import Personal
from src.core.models.sectores import Sectores
from src.core.models.tipo_menu import TipoMenu
from src.core.models.enums import Condicion
from datetime import datetime, timezone, date
from sqlalchemy import Date, cast, func, literal_column, select
from src.core.models.enums import EstadoPedido

def crear_pedido(pedido: Pedido) -> Pedido:
    """Guarda un pedido (sin detalles) y lo devuelve."""
    db.session.add(pedido)
    db.session.commit()
    return pedido


def listar_pedidos():
    """Devuelve todos los pedidos registrados."""
    return db.session.query(Pedido).all()


def obtener_pedido(sector_id: int, fecha) -> Pedido | None:
    """Busca el pedido de un sector para una fecha; devuelve None si no existe."""
    return db.session.query(Pedido).filter_by(sector_id=sector_id, fecha=fecha).first()


def actualizar_pedido(id: int, **campos) -> Pedido | None:
    """Actualiza los campos indicados de un pedido; devuelve None si no existe."""
    pedido = db.session.get(Pedido, id)
    if pedido is None:
        return None
    for campo, valor in campos.items():
        setattr(pedido, campo, valor)
    db.session.commit()
    return pedido


def obtener_comidas_autorizadas(fecha=None, dni=None, nombre=None, sector_id=None, tipo_comida=None, person_id=None):
    """Consulta las comidas autorizadas aplicando los filtros recibidos.

    Exige al menos un filtro (person_id alcanza por sí solo). Devuelve
    (exito, mensaje_error, resultados), donde cada resultado es una tupla
    (detalle, pedido, persona, sector, tipo_menu, detalle_entrega).
    """
    # Si viene person_id, no exigimos otros filtros de búsqueda
    if not any([fecha, dni, nombre, sector_id, tipo_comida, person_id]):
        return False, "Debe especificar al menos un filtro de búsqueda.", []

    query = db.session.query(DetallePedido, Pedido, Personal, Sectores, TipoMenu, DetalleEntrega)\
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)\
        .join(Personal, DetallePedido.persona_id == Personal.id)\
        .outerjoin(Sectores, Personal.sector_id == Sectores.id)\
        .join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)\
        .outerjoin(DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id)\
        .filter(DetallePedido.autorizado == True)\
        .filter(Pedido.estado == EstadoPedido.autorizado.value)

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


def obtener_pedido_por_id(id: int) -> Pedido | None:
    """Devuelve un pedido por su ID, o None si no existe."""
    return db.session.get(Pedido, id)


def reemplazar_detalles_de_pedido(pedido: Pedido, filas: list) -> Pedido:
    """Reemplaza todas las solicitudes nominadas de un pedido por las nuevas."""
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
    """Elimina un pedido y todas sus solicitudes nominadas."""
    try:
        db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).delete()
        db.session.delete(pedido)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise   


def _aplicar_filtros_pedido(query, filtros: dict):
    """Aplica filtros comunes a una query de pedidos. No filtra por sector."""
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
    return query


def listar_pedidos_filtrados(sector_id: int, filtros: dict, pagina: int, por_pagina: int = 25):
    """Pedidos de un sector con filtros y paginación. Devuelve (pedidos, total)."""
    query = db.session.query(Pedido).filter(Pedido.sector_id == sector_id)
    query = _aplicar_filtros_pedido(query, filtros)

    total = query.count()
    pedidos = (query.order_by(Pedido.fecha.desc())
                    .offset((pagina - 1) * por_pagina)
                    .limit(por_pagina)
                    .all())
    return pedidos, total


def listar_pedidos_filtrados_todos_sectores(filtros: dict, pagina: int, por_pagina: int = 25):
    """Pedidos de todos los sectores con filtros y paginación. sector_id es opcional en filtros. Devuelve (pedidos, total)."""
    query = db.session.query(Pedido)
    if filtros.get("sector_id"):
        query = query.filter(Pedido.sector_id == filtros["sector_id"])
    query = _aplicar_filtros_pedido(query, filtros)

    total = query.count()
    pedidos = (query.order_by(Pedido.fecha.desc())
                    .offset((pagina - 1) * por_pagina)
                    .limit(por_pagina)
                    .all())
    return pedidos, total


def totales_de_pedidos(pedido_ids: list, filtros: dict, solo_autorizados: bool = False):
    """Cantidad de detalles por pedido, comida y tipo de menú.
    Si solo_autorizados=True, cuenta solo detalles con autorizado=True.
    """
    query = (db.session.query(DetallePedido.pedido_id, DetallePedido.tipo_comida,
                              DetallePedido.tipo_menu_id, func.count())
                       .filter(DetallePedido.pedido_id.in_(pedido_ids)))
    if solo_autorizados:
        query = query.filter(DetallePedido.autorizado.is_(True))
    if filtros.get("tipo_comida"):
        query = query.filter(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if filtros.get("tipo_menu_id"):
        query = query.filter(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])
    return query.group_by(DetallePedido.pedido_id, DetallePedido.tipo_comida,
                          DetallePedido.tipo_menu_id).all()


def autorizar_pedido_completo(pedido_id: int, decisiones: list, usuario_id: int, updated_at_recibido: datetime):
    """Autoriza/rechaza solicitudes de un pedido verificando concurrencia optimista con updated_at."""
    try:
        # 1) UPDATE condicionado: estado compatible Y fecha de modificación exacta
        resultado = db.session.query(Pedido).filter(
            Pedido.id == pedido_id,
            Pedido.estado.in_([EstadoPedido.confirmado.value, EstadoPedido.autorizado.value]),
            Pedido.updated_at == updated_at_recibido  # Control de concurrencia
        ).update({
            "estado": EstadoPedido.autorizado.value,
            "revisado_por": usuario_id,
            "revisado_en": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc), # Se actualiza para invalidad lecturas previas
        }, synchronize_session=False)

        # Si no se afectó ninguna fila, significa que hubo un conflicto de concurrencia o estado inválido
        if resultado == 0:
            db.session.rollback()
            return False, "conflicto"

        # 2) Actualizar cada detalle
        for decision in decisiones:
            detalle_id = decision["id"]
            autorizado = decision["autorizado"]
            db.session.query(DetallePedido).filter(
                DetallePedido.id == detalle_id,
                DetallePedido.pedido_id == pedido_id
            ).update({"autorizado": autorizado}, synchronize_session=False)

        db.session.commit()
        return True, None
    except Exception:
        db.session.rollback()
        raise

def _resumen_agrupado(filtros: dict, agrupar: list, medidas: list) -> list:
    """Consulta base de los resúmenes: filtra y agrupa solicitudes nominadas.

    'medidas' son las columnas calculadas (expresiones con label) que cada
    resumen quiere devolver. Cada fila es un dict con las claves del
    agrupamiento más las medidas.
    """
    unidades = {"dia": "day", "semana": "week", "mes": "month"}
    columnas = []  # (clave, expresión)
    for criterio in agrupar:
        if criterio in unidades:
            # literal_column: el mismo texto en SELECT y GROUP BY (un parámetro bind rompería el GROUP BY)
            unidad = literal_column(f"'{unidades[criterio]}'")
            columnas.append(("periodo", cast(func.date_trunc(unidad, Pedido.fecha), Date)))
        elif criterio == "sector":
            columnas.append(("sector_id", Pedido.sector_id))
            columnas.append(("sector", Sectores.nombre))
        elif criterio == "comida":
            columnas.append(("tipo_comida", DetallePedido.tipo_comida))
        elif criterio == "tipo_menu":
            columnas.append(("tipo_menu_id", DetallePedido.tipo_menu_id))
            columnas.append(("tipo_menu", TipoMenu.nombre))

    consulta = (
        select(*[expr.label(clave) for clave, expr in columnas], *medidas)
        .select_from(DetallePedido)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
    )
    if "sector" in agrupar:
        consulta = consulta.join(Sectores, Pedido.sector_id == Sectores.id)
    if "tipo_menu" in agrupar:
        consulta = consulta.join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)

    if filtros.get("fecha_desde"):
        consulta = consulta.where(Pedido.fecha >= filtros["fecha_desde"])
    if filtros.get("fecha_hasta"):
        consulta = consulta.where(Pedido.fecha <= filtros["fecha_hasta"])
    if filtros.get("sector_id"):
        consulta = consulta.where(Pedido.sector_id == filtros["sector_id"])
    if filtros.get("tipo_comida"):
        consulta = consulta.where(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if filtros.get("tipo_menu_id"):
        consulta = consulta.where(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])

    if columnas:
        expresiones = [expr for _, expr in columnas]
        consulta = consulta.group_by(*expresiones).order_by(*expresiones)
    return [dict(fila._mapping) for fila in db.session.execute(consulta)]


def resumen_pedidos(filtros: dict, agrupar: list) -> list:
    """Resumen de comidas pedidas: total, regulares y excepciones."""
    return _resumen_agrupado(filtros, agrupar, [
        func.count().label("total"),
        func.count().filter(DetallePedido.condicion == Condicion.regular.value).label("regulares"),
        func.count().filter(DetallePedido.condicion == Condicion.excepcion.value).label("excepciones"),
    ])


def resumen_autorizaciones(filtros: dict, agrupar: list) -> list:
    """Resumen de comidas pedidas vs. autorizadas (la diferencia la calcula el service)."""
    return _resumen_agrupado(filtros, agrupar, [
        func.count().label("pedidas"),
        func.count().filter(DetallePedido.autorizado.is_(True)).label("autorizadas"),
    ])


def resumen_entregas(filtros: dict, agrupar: list) -> list:
    """Resumen de comidas autorizadas vs. entregadas agrupado según filtros."""
    unidades = {"dia": "day", "semana": "week", "mes": "month"}
    columnas = []
    for criterio in agrupar:
        if criterio in unidades:
            unidad = literal_column(f"'{unidades[criterio]}'")
            columnas.append(("periodo", cast(func.date_trunc(unidad, Pedido.fecha), Date)))
        elif criterio == "sector":
            columnas.append(("sector_id", Pedido.sector_id))
            columnas.append(("sector", Sectores.nombre))
        elif criterio == "comida":
            columnas.append(("tipo_comida", DetallePedido.tipo_comida))
        elif criterio == "tipo_menu":
            columnas.append(("tipo_menu_id", DetallePedido.tipo_menu_id))
            columnas.append(("tipo_menu", TipoMenu.nombre))

    consulta = (
        select(*[expr.label(clave) for clave, expr in columnas],
               func.count().label("autorizadas"),
               func.count(DetalleEntrega.id).label("entregadas"))
        .select_from(DetallePedido)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
        .outerjoin(DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id)
    )
    if "sector" in agrupar:
        consulta = consulta.join(Sectores, Pedido.sector_id == Sectores.id)
    if "tipo_menu" in agrupar:
        consulta = consulta.join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)

    # Filtros base: solo solicitudes autorizadas y pedido en estado autorizado
    consulta = consulta.where(DetallePedido.autorizado.is_(True))
    consulta = consulta.where(Pedido.estado == EstadoPedido.autorizado.value)

    if filtros.get("fecha_desde"):
        consulta = consulta.where(Pedido.fecha >= filtros["fecha_desde"])
    if filtros.get("fecha_hasta"):
        consulta = consulta.where(Pedido.fecha <= filtros["fecha_hasta"])
    if filtros.get("sector_id"):
        consulta = consulta.where(Pedido.sector_id == filtros["sector_id"])
    if filtros.get("tipo_comida"):
        consulta = consulta.where(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if filtros.get("tipo_menu_id"):
        consulta = consulta.where(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])

    if columnas:
        expresiones = [expr for _, expr in columnas]
        consulta = consulta.group_by(*expresiones).order_by(*expresiones)
    return [dict(fila._mapping) for fila in db.session.execute(consulta)]

def sector_con_comida_de_persona(persona_id, fecha, tipo_comida, sector_id):
    """Devuelve el nombre del otro sector que ya pidió esa comida para esa persona en esa fecha, o None."""
    fila = (
        db.session.query(Sectores.nombre)
        .select_from(DetallePedido)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
        .join(Sectores, Pedido.sector_id == Sectores.id)
        .filter(
            DetallePedido.persona_id == persona_id,
            DetallePedido.tipo_comida == tipo_comida,
            Pedido.fecha == fecha,
            Pedido.sector_id != sector_id,
            Pedido.estado != EstadoPedido.rechazado.value,
        )
        .first()
    )
    return fila[0] if fila else None



def fechas_con_pedido(sector_id: int, fechas: list) -> set:
    """Devuelve las fechas de la lista en las que el sector ya tiene un pedido."""
    filas = (
        db.session.query(Pedido.fecha)
        .filter(Pedido.sector_id == sector_id, Pedido.fecha.in_(fechas))
        .all()
    )
    return {fecha for (fecha,) in filas}


def crear_pedidos_con_detalles(lotes: list) -> list:
    """Guarda varios pedidos con sus solicitudes en una sola transacción.

    Recibe una lista de tuplas (pedido, detalles). Si falla alguno no se
    guarda ninguno. Devuelve los pedidos creados, en el mismo orden.
    """
    try:
        for pedido, detalles in lotes:
            db.session.add(pedido)
            db.session.flush()   # genera pedido.id sin cerrar la transacción
            for d in detalles:
                d.pedido_id = pedido.id
                db.session.add(d)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return [pedido for pedido, _ in lotes]

def obtener_fechas_con_conteo_detalles(
    fecha_desde: date, 
    fecha_hasta: date, 
    sector_id: int | None = None, 
    estado: str | None = None
) -> list[dict]:
    """
    Retorna el listado de fechas ordenado cronológicamente con la cantidad 
    de solicitudes (DetallePedido) pendientes, autorizadas y rechazadas.
    """
    query = (
        db.session.query(
            Pedido.fecha.label("fecha"),
            func.count(DetallePedido.id).filter(Pedido.estado == EstadoPedido.confirmado.value).label("pendientes"),
            func.count(DetallePedido.id).filter(DetallePedido.autorizado.is_(True)).label("autorizados"),
            func.count(DetallePedido.id).filter(
                (DetallePedido.autorizado.is_(False)) | (Pedido.estado == EstadoPedido.rechazado.value)
            ).label("rechazados")
        )
        .join(DetallePedido, DetallePedido.pedido_id == Pedido.id)
        .filter(Pedido.fecha >= fecha_desde)
        .filter(Pedido.fecha <= fecha_hasta)
    )

    if sector_id:
        query = query.filter(Pedido.sector_id == sector_id)

    if estado:
        query = query.filter(Pedido.estado == estado)

    # Agrupamos y ordenamos por fecha de manera ascendente
    resultados = query.group_by(Pedido.fecha).order_by(Pedido.fecha.asc()).all()

    return [
        {
            "fecha": r.fecha.isoformat() if isinstance(r.fecha, (date, datetime)) else str(r.fecha),
            "pendientes": r.pendientes,
            "autorizados": r.autorizados,
            "rechazados": r.rechazados,
        }
        for r in resultados
    ]