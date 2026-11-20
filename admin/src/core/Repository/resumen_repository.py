from sqlalchemy import Date, cast, func, literal_column, select

from src.core.database import db
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import Condicion, EstadoPedido
from src.core.models.pedido import Pedido
from src.core.models.sectores import Sectores
from src.core.models.tipo_menu import TipoMenu

UNIDADES_PERIODO = {"dia": "day", "semana": "week", "mes": "month"}
# Valor del filtro "condicion" -> valor guardado en detalle_pedidos.condicion
CONDICIONES_FILTRO = {
    "regular": Condicion.regular.value,
    "excepcion": Condicion.excepcion.value,
}


def _columnas_agrupamiento(agrupar: list) -> list:
    """Devuelve las columnas (clave, expresión) que corresponden a cada criterio de agrupamiento."""
    columnas = []
    for criterio in agrupar:
        if criterio in UNIDADES_PERIODO:
            # literal_column: el mismo texto en SELECT y GROUP BY (un parámetro bind rompería el GROUP BY)
            unidad = literal_column(f"'{UNIDADES_PERIODO[criterio]}'")
            columnas.append(("periodo", cast(func.date_trunc(unidad, Pedido.fecha), Date)))
        elif criterio == "sector":
            columnas.append(("sector_id", Pedido.sector_id))
            columnas.append(("sector", Sectores.nombre))
        elif criterio == "comida":
            columnas.append(("tipo_comida", DetallePedido.tipo_comida))
        elif criterio == "tipo_menu":
            columnas.append(("tipo_menu_id", DetallePedido.tipo_menu_id))
            columnas.append(("tipo_menu", TipoMenu.nombre))
        elif criterio == "condicion":
            columnas.append(("condicion", DetallePedido.condicion))
    return columnas


def _medidas_condicion() -> list:
    """Cuenta regulares, excepciones y residentes de las filas que entran en la consulta.

    Los almuerzos de residentes no son Regular ni Excepción: se cuentan aparte
    como "residentes" (todo lo que no sea una de las dos condiciones).
    """
    regular = Condicion.regular.value
    excepcion = Condicion.excepcion.value
    return [
        func.count().filter(DetallePedido.condicion == regular).label("regulares"),
        func.count().filter(DetallePedido.condicion == excepcion).label("excepciones"),
        func.count().filter(DetallePedido.condicion.not_in([regular, excepcion])).label("residentes"),
    ]


def _armar_consulta(filtros: dict, agrupar: list, medidas: list, con_entregas: bool = False):
    """Arma la consulta base de los resúmenes: filtra y agrupa solicitudes nominadas.

    'medidas' son las columnas calculadas (expresiones con label) que cada
    resumen quiere devolver. Con con_entregas=True se une con las entregas y
    solo se consideran solicitudes autorizadas de pedidos autorizados.
    """
    columnas = _columnas_agrupamiento(agrupar)
    consulta = (
        select(*[expr.label(clave) for clave, expr in columnas], *medidas)
        .select_from(DetallePedido)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
    )
    if con_entregas:
        consulta = consulta.outerjoin(DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id)
    if "sector" in agrupar:
        consulta = consulta.join(Sectores, Pedido.sector_id == Sectores.id)
    if "tipo_menu" in agrupar:
        consulta = consulta.join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)

    if con_entregas:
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
    if filtros.get("estado"):
        consulta = consulta.where(Pedido.estado == filtros["estado"])
    if filtros.get("condicion") in CONDICIONES_FILTRO:  # "todas" no filtra
        consulta = consulta.where(DetallePedido.condicion == CONDICIONES_FILTRO[filtros["condicion"]])

    if columnas:
        expresiones = [expr for _, expr in columnas]
        consulta = consulta.group_by(*expresiones).order_by(*expresiones)
    return consulta


def _ejecutar(consulta) -> list:
    """Ejecuta la consulta y devuelve cada fila como diccionario."""
    return [dict(fila._mapping) for fila in db.session.execute(consulta)]


def resumen_pedidos(filtros: dict, agrupar: list) -> list:
    """Resumen de comidas pedidas: total, regulares, excepciones y residentes."""
    return _ejecutar(_armar_consulta(filtros, agrupar, [
        func.count().label("total"),
        *_medidas_condicion(),
    ]))


def resumen_autorizaciones(filtros: dict, agrupar: list) -> list:
    """Resumen de comidas pedidas vs. autorizadas (la diferencia la calcula el service).

    Regulares, excepciones y residentes cuentan las comidas pedidas.
    """
    return _ejecutar(_armar_consulta(filtros, agrupar, [
        func.count().label("pedidas"),
        func.count().filter(
            DetallePedido.autorizado.is_(True),
            Pedido.estado == EstadoPedido.autorizado.value,
        ).label("autorizadas"),
        *_medidas_condicion(),
    ]))


def resumen_entregas(filtros: dict, agrupar: list) -> list:
    """Resumen de comidas autorizadas vs. entregadas (la diferencia la calcula el service).

    Regulares, excepciones y residentes cuentan las comidas autorizadas.
    """
    return _ejecutar(_armar_consulta(filtros, agrupar, [
        func.count().label("autorizadas"),
        func.count(DetalleEntrega.id).label("entregadas"),
        *_medidas_condicion(),
    ], con_entregas=True))