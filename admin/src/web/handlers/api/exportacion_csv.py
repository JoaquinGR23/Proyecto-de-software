from flask import Response, request

from .errores_api import api_error

from src.core.services import exportacion_service as exportacion


def respuesta_csv(contenido: str, nombre_archivo: str) -> Response:
    """Devuelve el CSV como descarga de archivo (text/csv, UTF-8)."""
    return Response(
        contenido,
        status=200,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )


def validar_exportacion():
    """Chequeos previos de un endpoint que acepta formato=csv.

    Devuelve (formato, respuesta_de_error). Si formato es "csv" exige un rol
    habilitado (403) y el rango de fechas (400). Con formato inválido: 400.
    """
    formato, errores = exportacion.validar_formato(request.args)
    if errores:
        return None, api_error(400, "Parámetros inválidos", errors=errores)
    if formato == "csv":
        if request.usuario_actual.get("rol") not in exportacion.ROLES_EXPORTACION:
            return None, api_error(403, "Solo el Servicio de Alimentación puede exportar a CSV.")
        errores = exportacion.validar_rango_obligatorio(request.args)
        if errores:
            return None, api_error(400, "Parámetros inválidos", errors=errores)
    return formato, None


def exportar_comidas_autorizadas_csv():
    """Atiende GET /authorized-meals?formato=csv.

    Devuelve la respuesta (CSV o error) o None si no se pidió CSV, para que el
    endpoint siga con su listado JSON normal.
    """
    formato, error = validar_exportacion()
    if error is not None:
        return error
    if formato != "csv":
        return None
    contenido, nombre, errores = exportacion.exportar_comidas_autorizadas(request.args)
    if errores:
        return api_error(400, "Parámetros inválidos", errors=errores)
    return respuesta_csv(contenido, nombre)