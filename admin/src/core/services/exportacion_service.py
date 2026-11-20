import csv
import io

from src.core.Repository import exportacion_repository as repo
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.services.validaciones import (
    validar_entero,
    validar_fecha_iso,
    validar_opcion,
)

FORMATOS = ("json", "csv")
# Roles que pueden exportar: el Servicio de Alimentación (el Administrador tiene todos los permisos)
ROLES_EXPORTACION = ("Servicio de Alimentación", "Administrador")
# Con BOM al inicio Excel reconoce el UTF-8 y muestra bien las tildes
BOM_UTF8 = "﻿"
MENSAJE_RANGO = "El rango de fechas es obligatorio para exportar a CSV."
CAMPOS_RANGO = ("fecha_desde", "fecha_hasta")

# Resúmenes: columna de cada criterio de agrupamiento (clave de la fila, encabezado)
COLUMNAS_AGRUPAMIENTO = {
    "dia": ("periodo", "Día"),
    "semana": ("periodo", "Semana (lunes)"),
    "mes": ("periodo", "Mes (primer día)"),
    "sector": ("sector", "Sector"),
    "comida": ("tipo_comida", "Tipo de comida"),
    "tipo_menu": ("tipo_menu", "Tipo de menú"),
    "condicion": ("condicion", "Condición"),
}
ENCABEZADOS_MEDIDAS = {
    "total": "Total",
    "regulares": "Regulares",
    "excepciones": "Excepciones",
    "residentes": "Residentes",
    "pedidas": "Pedidas",
    "autorizadas": "Autorizadas",
    "diferencia": "Diferencia",
    "entregadas": "Entregadas",
}
ENCABEZADO_TOTAL = "Total general"

ENCABEZADOS_COMIDAS = [
    "Apellido y nombre", "DNI", "Sector", "Desayuno", "Almuerzo", "Merienda", "Cena", "Tipo de menú",
]


def validar_formato(args):
    """Valida el parámetro opcional 'formato'. Devuelve (formato, errores).

    Sin parámetro el formato es "json". Solo se aceptan "json" y "csv".
    """
    if "formato" not in args:
        return "json", {}
    valor = (args.get("formato") or "").strip().lower()
    if valor not in FORMATOS:
        return None, {"formato": f"Formato inválido. Valores permitidos: {', '.join(FORMATOS)}."}
    return valor, {}


def validar_rango_obligatorio(args):
    """Para exportar, fecha_desde y fecha_hasta son obligatorias. Devuelve los errores."""
    return {
        campo: MENSAJE_RANGO
        for campo in CAMPOS_RANGO
        if not (args.get(campo) or "").strip()
    }


def _celda_segura(valor):
    """Evita la inyección de fórmulas: un texto que empieza con = + - @ se guarda como texto."""
    if isinstance(valor, str) and valor[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + valor
    return valor


def _a_csv(encabezados: list, filas: list) -> str:
    """Arma el texto CSV (UTF-8 con BOM, separador coma, saltos \\r\\n)."""
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\r\n")
    escritor.writerow(encabezados)
    for fila in filas:
        escritor.writerow([_celda_segura(v) for v in fila])
    return BOM_UTF8 + salida.getvalue()


def csv_resumen(resultado: dict, medidas: tuple) -> str:
    """Convierte un resumen (el mismo dict del JSON) en CSV.

    Una columna por criterio de agrupamiento (en el orden pedido) y una por
    medida. Si hay agrupamiento, la última fila es el total general.
    """
    agrupar = resultado["agrupar_por"]
    columnas = [COLUMNAS_AGRUPAMIENTO[a] for a in agrupar]
    encabezados = [titulo for _, titulo in columnas] + [ENCABEZADOS_MEDIDAS[m] for m in medidas]
    filas = [
        [fila[clave] for clave, _ in columnas] + [fila[m] for m in medidas]
        for fila in resultado["data"]
    ]
    if agrupar:
        total = resultado["total_general"]
        filas.append([ENCABEZADO_TOTAL] + [""] * (len(columnas) - 1) + [total[m] for m in medidas])
    return _a_csv(encabezados, filas)


def nombre_archivo(prefijo: str, filtros: dict) -> str:
    """Nombre del archivo descargado, por ejemplo resumen_pedidos_2026-11-14_a_2026-11-17.csv."""
    return f"{prefijo}_{filtros['fecha_desde']}_a_{filtros['fecha_hasta']}.csv"


def validar_filtros_comidas(args):
    """Valida los filtros de la exportación de comidas autorizadas.

    El rango de fechas es obligatorio. Devuelve (filtros, errores).
    """
    errores = validar_rango_obligatorio(args)
    filtros = {}

    for campo in CAMPOS_RANGO:
        if campo not in errores:
            filtros[campo] = validar_fecha_iso(
                errores, campo, args[campo].strip(), f"El parámetro {campo}"
            )
    if filtros.get("fecha_desde") and filtros.get("fecha_hasta") \
            and filtros["fecha_desde"] > filtros["fecha_hasta"]:
        errores["rango_fechas"] = "fecha_desde no puede ser posterior a fecha_hasta."

    if args.get("sector"):
        sector_id = validar_entero(errores, "sector", args["sector"], "El parámetro sector", minimo=1)
        if sector_id is not None and obtener_sector_por_id(sector_id) is None:
            errores["sector"] = "El sector no existe."
        filtros["sector_id"] = sector_id

    if args.get("tipo_comida"):
        filtros["tipo_comida"] = validar_opcion(
            errores, "tipo_comida", args["tipo_comida"].strip().lower(),
            repo.COMIDAS, "Tipo de comida",
        )
    if args.get("tipo_menu_id"):
        filtros["tipo_menu_id"] = validar_entero(
            errores, "tipo_menu_id", args["tipo_menu_id"], "El parámetro tipo_menu_id", minimo=1
        )
    if args.get("condicion"):
        filtros["condicion"] = args["condicion"].strip()
    if args.get("estado"):
        filtros["estado"] = args["estado"].strip().lower()

    if args.get("dni"):
        filtros["dni"] = args["dni"].strip()
    if args.get("nombre"):
        filtros["nombre"] = args["nombre"].strip()
    filtros["solo_pendientes"] = args.get("solo_pendientes", "false").lower() == "true"
    return filtros, errores


def csv_comidas_autorizadas(filas: list) -> str:
    """Convierte las filas por persona en CSV: apellido y nombre, DNI, sector, comidas y tipo de menú."""
    return _a_csv(ENCABEZADOS_COMIDAS, [
        [f"{f['apellido']}, {f['nombre']}", f["dni"], f["sector"],
         f["desayuno"], f["almuerzo"], f["merienda"], f["cena"], f["tipo_menu"]]
        for f in filas
    ])


def exportar_comidas_autorizadas(args):
    """Genera el CSV de comidas autorizadas. Devuelve (contenido, nombre_archivo, errores)."""
    filtros, errores = validar_filtros_comidas(args)
    if errores:
        return None, None, errores
    filas = repo.comidas_autorizadas_por_persona(filtros)
    nombre = nombre_archivo("comidas_autorizadas", {k: v.isoformat() for k, v in filtros.items() if k in CAMPOS_RANGO})
    return csv_comidas_autorizadas(filas), nombre, None