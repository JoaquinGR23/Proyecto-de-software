from dataclasses import dataclass
from flask import render_template, request
from werkzeug.exceptions import HTTPException
import logging

from src.web.handlers.api.errores_api import api_error


@dataclass
class HTTPError:
    """Clase para representar errores HTTP de manera estructurada."""
    code: int
    message: str
    description: str


def not_found(e):
    """Manejador de error para páginas no encontradas (404)."""
    if request.path.startswith('/api/'):
        return api_error(404, "Página no encontrada")
    error = HTTPError(
        code=404,
        message="Página no encontrada",
        description="Lo sentimos, la página que estás buscando no se pudo encontrar."
    )
    return render_template('error.html', error=error), 404


def method_not_allowed(e):
    """Manejador de error para método no permitido (405)."""
    if request.path.startswith('/api/'):
        return api_error(405, "Método no permitido")
    error = HTTPError(
        code=405,
        message="Método no permitido",
        description="El método HTTP solicitado no está permitido para esta ruta."
    )
    return render_template('error.html', error=error), 405


def unauthorized(e):
    """Manejador de error para acceso no autorizado (401)."""
    if request.path.startswith('/api/'):
        return api_error(401, "Acceso no autorizado")
    error = HTTPError(
        code=401,
        message="Acceso no autorizado",
        description="No tienes permiso para acceder a esta página. Por favor, verifica tus credenciales o contacta al administrador si crees que esto es un error."
    )
    return render_template('error.html', error=error), 401


def internal_server_error(e):
    """Manejador de error para errores internos del servidor (500).

    Loguea el traceback completo con método, ruta y IP del cliente.
    NUNCA loguea body, headers de Authorization ni cookies.
    """
    logger = logging.getLogger("error.internal_server_error")
    logger.exception(
        "Error 500: method=%s path=%s remote_addr=%s",
        request.method,
        request.path,
        request.remote_addr
    )
    if request.path.startswith('/api/'):
        return api_error(500, "Error interno del servidor")
    error = HTTPError(
        code=500,
        message="Error interno del servidor",
        description="Lo sentimos, algo salió mal en nuestro lado. Por favor, intenta nuevamente más tarde o contacta al soporte si el problema persiste."
    )
    return render_template('error.html', error=error), 500


def forbidden(e):
    """Manejador de error para acceso prohibido (403)."""
    if request.path.startswith('/api/'):
        return api_error(403, "Acceso prohibido")
    error = HTTPError(
        code=403,
        message="Acceso prohibido",
        description="No tienes permiso para acceder a esta página. Por favor, verifica tus credenciales o contacta al administrador si crees que esto es un error."
    )
    return render_template('error.html', error=error), 403

MENSAJES_HTTP = {
    400: "Solicitud inválida. Verifique que el cuerpo sea un JSON válido.",
    415: "Tipo de contenido no soportado. Use application/json.",
}


def http_exception(e: HTTPException):
    """Manejador genérico para errores HTTP sin handler específico (400, 415, 413, etc.).

    En rutas /api/ devuelve el formato unificado; en el resto de las rutas
    devuelve la respuesta por defecto de Flask.
    """
    if request.path.startswith('/api/'):
        codigo = e.code or 500
        mensaje = MENSAJES_HTTP.get(codigo, e.description or e.name)
        return api_error(codigo, mensaje)
    return e