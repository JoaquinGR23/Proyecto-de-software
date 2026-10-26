from datetime import date

from src.core.models.enums import TipoComida
from src.core.Repository import pedido_repository as repo
from src.core.Repository.menu_repository import obtener_tipo_menu_por_id
from src.core.Repository.sectores_repository import obtener_sector_por_id

PERIODOS = ("dia", "semana", "mes")
AGRUPACIONES = PERIODOS + ("sector", "comida", "tipo_menu")


def _fecha(valor: str, campo: str, errores: dict):
    """Convierte 'AAAA-MM-DD' a date; si falla, registra el error y devuelve None."""
    try:
        return date.fromisoformat(valor)
    except ValueError:
        errores[campo] = "Debe tener formato AAAA-MM-DD."
        return None


def _entero(valor: str, campo: str, errores: dict):
    """Convierte a entero positivo; si falla, registra el error y devuelve None."""
    if not valor.isdigit() or int(valor) <= 0:
        errores[campo] = "Debe ser un número entero positivo."
        return None
    return int(valor)


def validar_filtros_resumen(args, sector_forzado=None):
    """Valida los filtros comunes a todos los resúmenes.

    Si 'sector_forzado' viene informado (Jefe de Servicio), se usa ese sector
    y se ignora el que mande el cliente.
    Devuelve (filtros, agrupar, errores).
    """
    errores, filtros = {}, {}

    if args.get("fecha_desde"):
        filtros["fecha_desde"] = _fecha(args["fecha_desde"], "fecha_desde", errores)
    if args.get("fecha_hasta"):
        filtros["fecha_hasta"] = _fecha(args["fecha_hasta"], "fecha_hasta", errores)
    if filtros.get("fecha_desde") and filtros.get("fecha_hasta") \
            and filtros["fecha_desde"] > filtros["fecha_hasta"]:
        errores["rango_fechas"] = "fecha_desde no puede ser posterior a fecha_hasta."

    if sector_forzado is not None:
        filtros["sector_id"] = sector_forzado
    elif args.get("sector_id"):
        sector_id = _entero(args["sector_id"], "sector_id", errores)
        if sector_id is not None and obtener_sector_por_id(sector_id) is None:
            errores["sector_id"] = "El sector no existe."
        filtros["sector_id"] = sector_id

    if args.get("tipo_comida"):
        if args["tipo_comida"] not in {t.value for t in TipoComida}:
            errores["tipo_comida"] = "Tipo de comida inválido."
        filtros["tipo_comida"] = args["tipo_comida"]

    if args.get("tipo_menu_id"):
        menu_id = _entero(args["tipo_menu_id"], "tipo_menu_id", errores)
        if menu_id is not None and obtener_tipo_menu_por_id(menu_id) is None:
            errores["tipo_menu_id"] = "El tipo de menú no existe."
        filtros["tipo_menu_id"] = menu_id

    agrupar = [a.strip() for a in args.get("agrupar_por", "").split(",") if a.strip()]
    invalidos = [a for a in agrupar if a not in AGRUPACIONES]
    if invalidos:
        errores["agrupar_por"] = f"Valores inválidos: {', '.join(invalidos)}. Permitidos: {', '.join(AGRUPACIONES)}."
    elif len(set(agrupar)) != len(agrupar):
        errores["agrupar_por"] = "No se puede repetir un criterio de agrupamiento."
    elif sum(a in PERIODOS for a in agrupar) > 1:
        errores["agrupar_por"] = "Solo se puede agrupar por un período (dia, semana o mes)."

    return filtros, agrupar, errores


MEDIDAS_PEDIDOS = ("total", "regulares", "excepciones")
MEDIDAS_AUTORIZACIONES = ("pedidas", "autorizadas", "diferencia")
MEDIDAS_ENTREGAS = ("autorizadas", "entregadas", "diferencia")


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