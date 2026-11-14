from flask import request, render_template, redirect, url_for, flash, session, current_app
from src.core.Repository.ajuste_repository import obtener_ajustes


PRIVADO_EXCEPTED_ENDPOINTS = {
    "auth.login",
    "auth.authenticate",
    "auth.logout",
    "ajustes_admin.ajustes_form",
    "ajustes_admin.ajustes_guardar",
}


def _es_admin(session) -> bool:
    """Verifica si el usuario en sesión es Administrador (rol_id == 1)."""
    return session.get("rol_id") == 1


def registrar_mantenimiento_middleware(app):
    """Registra el middleware de mantenimiento SOLO para la app privada (no-API)."""
    @app.before_request
    def verificar_mantenimiento():
        # Solo aplica a rutas NO-API
        if request.path.startswith("/api/"):
            return None

        if request.path.startswith("/static/"):
            return None

        if request.endpoint in PRIVADO_EXCEPTED_ENDPOINTS:
            return None

        ajustes = obtener_ajustes()
        sitio_deshabilitado = ajustes and ajustes.sitio_deshabilitado
        es_admin = _es_admin(session)
        
        # Log temporal de diagnóstico
        current_app.logger.debug(
            "MANTENIMIENTO: endpoint=%s path=%s sitio_deshabilitado=%s es_admin=%s",
            request.endpoint, request.path, sitio_deshabilitado, es_admin
        )

        if not sitio_deshabilitado:
            return None

        # Mantenimiento activo: comportamiento app privada
        if es_admin:
            # Admin autenticado: redirige a ajustes con flash (salvo que ya esté en ajustes)
            if request.endpoint not in {"ajustes_admin.ajustes_form", "ajustes_admin.ajustes_guardar"}:
                flash("El sitio está en mantenimiento. Podés reactivarlo desde acá.", "warning")
                return redirect(url_for("ajustes_admin.ajustes_form"))
            return None  # Ya está en ajustes_form/guardar, deja pasar

        # Sin sesión o usuario no admin: muestra página de mantenimiento 503
        return render_template(
            "mantenimiento.html",
            mensaje=ajustes.mensaje_mantenimiento
        ), 503