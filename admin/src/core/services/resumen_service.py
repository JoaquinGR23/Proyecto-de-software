from datetime import date

from src.core.models.enums import EstadoPedido, TipoComida
from src.core.Repository import resumen_repository as repo
from src.core.Repository.menu_repository import obtener_tipo_menu_por_id
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.services.validaciones import (
    validar_entero,
    validar_fecha_iso,
    validar_opcion,
)

PERIODOS = ("dia", "semana", "mes")
AGRUPACIONES = PERIODOS + ("sector", "comida", "tipo_menu", "condicion")
CONDICIONES = ("regular", "excepcion", "todas")


def validar_filtros_resumen(args, sector_forzado=None):
    """Valida los filtros comunes a todos los resúmenes.

    Si 'sector_forzado' viene informado (Jefe de Servicio), se usa ese sector
    y se ignora el que mande el cliente.
    Devuelve (filtros, agrupar, errores).
    """
    errores, filtros = {}, {}

    if args.get("fecha_desde"):
        filtros["fecha_desde"] = validar_fecha_iso(
            errores, "fecha_desde", args["fecha_desde"], "El parámetro fecha_desde"
        )
    if args.get("fecha_hasta"):
        filtros["fecha_hasta"] = validar_fecha_iso(
            errores, "fecha_hasta", args["fecha_hasta"], "El parámetro fecha_hasta"
        )
    if filtros.get("fecha_desde") and filtros.get("fecha_hasta") \
            and filtros["fecha_desde"] > filtros["fecha_hasta"]:
        errores["rango_fechas"] = "fecha_desde no puede ser posterior a fecha_hasta."

    if sector_forzado is not None:
        filtros["sector_id"] = sector_forzado
    elif args.get("sector_id"):
        sector_id = validar_entero(
            errores, "sector_id", args["sector_id"], "El parámetro sector_id", minimo=1
        )
        if sector_id is not None and obtener_sector_por_id(sector_id) is None:
            errores["sector_id"] = "El sector no existe."
        filtros["sector_id"] = sector_id

    if args.get("tipo_comida"):
        filtros["tipo_comida"] = validar_opcion(
            errores, "tipo_comida", args["tipo_comida"],
            {t.value for t in TipoComida}, "Tipo de comida",
        )

    if args.get("tipo_menu_id"):
        menu_id = validar_entero(
            errores, "tipo_menu_id", args["tipo_menu_id"], "El parámetro tipo_menu_id", minimo=1
        )
        if menu_id is not None and obtener_tipo_menu_por_id(menu_id) is None:
            errores["tipo_menu_id"] = "El tipo de menú no existe."
        filtros["tipo_menu_id"] = menu_id

    if args.get("estado"):
        filtros["estado"] = validar_opcion(
            errores, "estado", args["estado"],
            {e.value for e in EstadoPedido}, "El estado del pedido",
        )

    if args.get("condicion"):
        # Se acepta con o sin tilde (excepcion / excepción) y en cualquier mayúscula
        condicion = args["condicion"].strip().lower().replace("ó", "o")
        filtros["condicion"] = validar_opcion(
            errores, "condicion", condicion, CONDICIONES, "La condición",
        )

    agrupar = [a.strip() for a in args.get("agrupar_por", "").split(",") if a.strip()]
    invalidos = [a for a in agrupar if a not in AGRUPACIONES]
    if invalidos:
        errores["agrupar_por"] = f"Valores inválidos: {', '.join(invalidos)}. Permitidos: {', '.join(AGRUPACIONES)}."
    elif len(set(agrupar)) != len(agrupar):
        errores["agrupar_por"] = "No se puede repetir un criterio de agrupamiento."
    elif sum(a in PERIODOS for a in agrupar) > 1:
        errores["agrupar_por"] = "Solo se puede agrupar por un período (dia, semana o mes)."

    return filtros, agrupar, errores


# Los almuerzos de residentes no son Regular ni Excepción: se informan aparte en "residentes".
# El total de pedidos es regulares + excepciones + residentes.
MEDIDAS_PEDIDOS = ("total", "regulares", "excepciones", "residentes")
# En autorizaciones y entregas, regulares/excepciones/residentes desglosan las comidas
# pedidas y las autorizadas respectivamente (la base de cada resumen).
MEDIDAS_AUTORIZACIONES = ("pedidas", "autorizadas", "diferencia", "regulares", "excepciones", "residentes")
MEDIDAS_ENTREGAS = ("autorizadas", "entregadas", "diferencia", "regulares", "excepciones", "residentes")


def _armar_resultado(filtros: dict, agrupar: list, filas: list, medidas: tuple) -> dict:
    """Da formato final al resumen: períodos en ISO y total general de cada medida."""
    for fila in filas:
        if "periodo" in fila:
            fila["periodo"] = fila["periodo"].isoformat()
    return {
        "filtros": {k: (v.isoformat() if isinstance(v, date) else v) for k, v in filtros.items()},
        "agrupar_por": agrupar,
        "data": filas,
        "total_general": {m: sum(f[m] for f in filas) for m in medidas},
    }


def resumen_de_pedidos(args, sector_forzado=None):
    """Arma el resumen de comidas pedidas. Devuelve (resultado, errores)."""
    filtros, agrupar, errores = validar_filtros_resumen(args, sector_forzado)
    if errores:
        return None, errores
    filas = repo.resumen_pedidos(filtros, agrupar)
    return _armar_resultado(filtros, agrupar, filas, MEDIDAS_PEDIDOS), None


def resumen_de_autorizaciones(args):
    """Arma el resumen de comidas pedidas vs. autorizadas, con su diferencia.

    Devuelve (resultado, errores).
    """
    filtros, agrupar, errores = validar_filtros_resumen(args)
    if errores:
        return None, errores
    filas = repo.resumen_autorizaciones(filtros, agrupar)
    for fila in filas:
        fila["diferencia"] = fila["pedidas"] - fila["autorizadas"]
    return _armar_resultado(filtros, agrupar, filas, MEDIDAS_AUTORIZACIONES), None


def resumen_de_entregas(args):
    """Arma el resumen de comidas autorizadas vs. entregadas, con su diferencia.

    Devuelve (resultado, errores).
    """
    filtros, agrupar, errores = validar_filtros_resumen(args)
    if errores:
        return None, errores
    filas = repo.resumen_entregas(filtros, agrupar)
    for fila in filas:
        fila["diferencia"] = fila["autorizadas"] - fila["entregadas"]
    return _armar_resultado(filtros, agrupar, filas, MEDIDAS_ENTREGAS), None