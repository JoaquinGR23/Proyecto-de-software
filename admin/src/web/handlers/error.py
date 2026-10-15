from dataclasses import dataclass
from flask import render_template, request
import logging


@dataclass
class HTTPError:
    """Clase para representar errores HTTP de manera estructurada."""
    code: int
    message: str
    description: str


def not_found(e):
    """Manejador de error para páginas no encontradas (404)."""
    error = HTTPError(
        code=404,
        message="Página no encontrada",
        description="Lo sentimos, la página que estás buscando no se pudo encontrar."
    )
    return render_template('error.html', error=error), 404


def unauthorized(e):
    """Manejador de error para acceso no autorizado (401)."""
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
    error = HTTPError(
        code=500,
        message="Error interno del servidor",
        description="Lo sentimos, algo salió mal en nuestro lado. Por favor, intenta nuevamente más tarde o contacta al soporte si el problema persiste."
    )
    return render_template('error.html', error=error), 500


def forbidden(e):
    """Manejador de error para acceso prohibido (403)."""
    error = HTTPError(
        code=403,
        message="Acceso prohibido",
        description="No tienes permiso para acceder a esta página. Por favor, verifica tus credenciales o contacta al administrador si crees que esto es un error."
    )
    return render_template('error.html', error=error), 403