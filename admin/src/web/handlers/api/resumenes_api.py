from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error
from .exportacion_csv import respuesta_csv, validar_exportacion

from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
)
from src.core.services import exportacion_service as exportacion
from src.core.services.resumen_service import (
    MEDIDAS_AUTORIZACIONES,
    MEDIDAS_ENTREGAS,
    MEDIDAS_PEDIDOS,
    resumen_de_autorizaciones,
    resumen_de_entregas,
    resumen_de_pedidos,
)

resumenes_api_bp = Blueprint('resumenes_api', __name__, url_prefix='/api/v1')


def _responder(resultado, formato, medidas, prefijo_archivo):
    """Devuelve el resumen como JSON o, con formato=csv, como archivo CSV con los mismos totales."""
    if formato == "csv":
        nombre = exportacion.nombre_archivo(prefijo_archivo, resultado["filtros"])
        return respuesta_csv(exportacion.csv_resumen(resultado, medidas), nombre)
    return jsonify(resultado), 200


@resumenes_api_bp.route('/summaries/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_resumen_pedidos():
    """Resumen de comidas pedidas. Jefe de Servicio: limitado a su propio sector (sin exportación CSV)."""
    formato, error = validar_exportacion()
    if error is not None:
        return error

    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None:
        return api_error(401, "Usuario no encontrado")

    sector_forzado = None
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        if usuario.sector_id is None:
            return api_error(400, "Ud. debe tener un sector asignado para consultar resúmenes")
        sector_forzado = usuario.sector_id

    resultado, errores = resumen_de_pedidos(request.args, sector_forzado)
    if errores:
        return api_error(400, "Parámetros inválidos", errors=errores)
    return _responder(resultado, formato, MEDIDAS_PEDIDOS, "resumen_pedidos")


@resumenes_api_bp.route('/summaries/authorizations', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_resumen_autorizaciones():
    """Resumen de comidas pedidas vs. autorizadas, con la diferencia (Servicio de Alimentación).

    Parámetro opcional 'medidas' (lista separada por comas): limita las columnas del CSV.
    Sin él se exportan todas.
    """
    formato, error = validar_exportacion()
    if error is not None:
        return error

    medidas = MEDIDAS_AUTORIZACIONES
    if request.args.get("medidas"):
        pedidas = tuple(m.strip() for m in request.args["medidas"].split(",") if m.strip())
        invalidas = [m for m in pedidas if m not in MEDIDAS_AUTORIZACIONES]
        if invalidas or not pedidas:
            return api_error(400, "Parámetros inválidos", errors={
                "medidas": f"Permitidas: {', '.join(MEDIDAS_AUTORIZACIONES)}."
            })
        medidas = pedidas

    resultado, errores = resumen_de_autorizaciones(request.args)
    if errores:
        return api_error(400, "Parámetros inválidos", errors=errores)
    return _responder(resultado, formato, medidas, "resumen_autorizaciones")


@resumenes_api_bp.route('/summaries/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_resumen_entregas():
    """Resumen de comidas autorizadas vs. entregadas, con la diferencia (Servicio de Alimentación)."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Resumen entregas consultado por usuario {request.usuario_actual.get('user_id')}")
    formato, error = validar_exportacion()
    if error is not None:
        return error
    resultado, errores = resumen_de_entregas(request.args)
    if errores:
        return api_error(400, "Parámetros inválidos", errors=errores)
    return _responder(resultado, formato, MEDIDAS_ENTREGAS, "resumen_entregas")