from flask import request, render_template, jsonify
from src.core.Repository.ajuste_repository import obtener_ajustes


EXCEPTED_ENDPOINTS = {
    "auth.login",
    "auth.authenticate",
    "auth.logout",
    "admin.ajustes_form",
    "admin.ajustes_guardar",
    "api.swagger_spec",
}


def registrar_mantenimiento_middleware(app):
    """Registra el middleware de mantenimiento en la aplicación Flask."""
    @app.before_request
    def verificar_mantenimiento():
        if request.path.startswith("/static/"):
            return None

        if request.endpoint in EXCEPTED_ENDPOINTS:
            return None

        if request.path.rstrip("/") == "/api/v1/configuration":
            return None

        ajustes = obtener_ajustes()
        if ajustes and ajustes.sitio_deshabilitado:
            if request.path.startswith("/api/"):
                return jsonify({
                    "status": "error",
                    "message": ajustes.mensaje_mantenimiento
                }), 503
            return render_template(
                "mantenimiento.html",
                mensaje=ajustes.mensaje_mantenimiento
            ), 503

        return None