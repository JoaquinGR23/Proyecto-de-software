"""Endpoints de autenticación y utilidades de token para la API.

Proporciona login tradicional, login con Google, cierre de sesión, verificación de
usuario y decoradores de autorización.
"""

import jwt
import logging
from functools import wraps
from datetime import date, datetime, timedelta, timezone
from flask import Blueprint, jsonify, request, current_app

from sqlalchemy import func

from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
)
from src.core.services.login_service import autenticar_usuario
from src.core.services.google_auth_service import (
    verificar_id_token,
    TokenGoogleInvalido,
    GoogleNoDisponible,
)
from src.web.handlers.api.errores_api import api_error

autenticacion_api_bp = Blueprint('autenticacion_api', __name__, url_prefix='/api/v1')


class UsuarioInactivoError(Exception):
    """El usuario existe pero está inactivo/bloqueado."""
    pass


class EsAdministradorError(Exception):
    """El usuario tiene rol Administrador y no puede usar el portal."""
    pass


class RolNoPermitidoError(Exception):
    """El rol del usuario no está permitido para el portal."""
    pass


def _get_secret_key():
    """Obtiene la SECRET_KEY desde la configuración de la app actual."""
    return current_app.config["SECRET_KEY"]

def _build_user_payload(usuario):
    """Construye el payload del usuario para /auth/me y /auth/login."""
    sector_data = None
    if getattr(usuario, 'sector', None):
        sector_data = {"id": usuario.sector.id, "nombre": usuario.sector.nombre}
    return {
        "id": usuario.id,
        "nombre": usuario.nombre,
        "apellido": usuario.apellido,
        "email": usuario.email,
        "rol": usuario.rol.nombre,
        "sector": sector_data
    }


def _validar_usuario_para_login(usuario):
    """Valida reglas de usuario que no dependen de contraseña.

    Lanza excepciones propias para que el handler las traduzca.
    """
    if not usuario.activo:
        raise UsuarioInactivoError()
    rol_nombre = usuario.rol.nombre
    if rol_nombre == 'Administrador':
        raise EsAdministradorError()
    # Roles permitidos para el portal
    roles_permitidos = {'Jefe de Servicio', 'Servicio de Alimentación', 'Sector Comedor'}
    if rol_nombre not in roles_permitidos:
        raise RolNoPermitidoError()


def _emitir_token_y_payload(usuario):
    """Emite JWT y payload de usuario con expiración según rol."""
    rol_nombre = usuario.rol.nombre
    if rol_nombre == 'Sector Comedor':
        exp_hours = current_app.config.get('JWT_EXP_HOURS_COMEDOR', 10)
    else:
        exp_hours = current_app.config.get('JWT_EXP_HOURS', 2)

    token = jwt.encode({
        "user_id": usuario.id,
        "email": usuario.email,
        "rol": rol_nombre,
        "rol_id": usuario.rol_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=exp_hours)
    }, _get_secret_key(), algorithm="HS256")

    user_payload = _build_user_payload(usuario)
    return token, user_payload


def token_requerido(f):
    """Decorador que exige un token JWT válido y un usuario vigente; responde 401 si no se cumple.

    Además de validar la firma y la expiración del token, recarga al usuario desde la base:
    si fue eliminado o bloqueado se rechaza, y el rol y el sector que usa el resto de la API
    son los actuales y no los que tenía al iniciar sesión.

    Si el sitio está en mantenimiento (ajustes.sitio_deshabilitado=True), responde 503
    DESPUÉS de validar el token (orden: 401 primero, 503 después).
    """
    @wraps(f)
    def decorada(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                # Se queda solo con la cadena del token después de "Bearer "
                token = auth_header.split(" ")[1]
            except IndexError:
                return api_error(401, "Formato inválido. Debe ser Bearer <token>")

        if not token:
            return api_error(401, "Falta el token de acceso")

        try:
            datos = jwt.decode(token, _get_secret_key(), algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return api_error(401, "El token ha expirado")
        except jwt.InvalidTokenError:
            return api_error(401, "Token inválido")

        if datos.get("user_id") is None:
            return api_error(401, "Token inválido")

        usuario = obtener_usuario_por_id(datos["user_id"])
        if usuario is None or not usuario.activo:
            return api_error(401, "Usuario inexistente o bloqueado")

        # Datos vigentes en la base: un cambio de rol o de sector se aplica sin volver a iniciar sesión
        datos["rol"] = usuario.rol.nombre
        datos["rol_id"] = usuario.rol_id
        datos["sector_id"] = usuario.sector_id
        request.usuario_actual = datos

        # Chequeo de mantenimiento DESPUÉS de validar token (401 primero, 503 después)
        from src.core.Repository.ajuste_repository import obtener_ajustes
        ajustes = obtener_ajustes()
        if ajustes and ajustes.sitio_deshabilitado:
            return api_error(503, ajustes.mensaje_mantenimiento)

        return f(*args, **kwargs)
    return decorada


def api_permission_required(modulo: str, accion: str):
    """Decorador para endpoints de API: chequea permiso en BD y devuelve 403 JSON."""
    def decorator(f):
        @wraps(f)
        def decorada(*args, **kwargs):
            from src.core.Repository.roles_repository import rol_tiene_permiso
            rol_id = request.usuario_actual.get("rol_id")
            if rol_id is None:
                return api_error(403, "Rol no encontrado en token")
            if not rol_tiene_permiso(rol_id, modulo, accion):
                return api_error(403, f"Sin permiso {accion} en {modulo}")
            return f(*args, **kwargs)
        return decorada
    return decorator


@autenticacion_api_bp.route('/status')
def status():
    """Verifica que la API esté activa."""
    return jsonify({"status": "ok", "message": "API de Gestión de Comidas activa"})

# region - AUTH - Endpoints

@autenticacion_api_bp.route('/auth/login', methods=['POST'])
def api_login():
    """Autentica con email y contraseña y devuelve un token JWT.

    Si el sitio está en mantenimiento (ajustes.sitio_deshabilitado=True), responde 503
    ANTES de validar credenciales.
    """
    logger = logging.getLogger(__name__)

    # Chequeo de mantenimiento ANTES de validar credenciales
    from src.core.Repository.ajuste_repository import obtener_ajustes
    ajustes = obtener_ajustes()
    if ajustes and ajustes.sitio_deshabilitado:
        return api_error(503, ajustes.mensaje_mantenimiento)

    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return api_error(400, "El cuerpo debe ser un JSON con email y password")
    email = datos.get("email")
    password = datos.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return api_error(400, "email y password son obligatorios y deben ser texto")

    user = autenticar_usuario(email, password)
    if user is None:
        logger.warning("Login API fallo email=%s motivo=credenciales_invalidas", email)
        return api_error(401, "Usuario o contraseña incorrectos")
    try:
        _validar_usuario_para_login(user)
    except UsuarioInactivoError:
        logger.warning("Login API fallo email=%s motivo=usuario_inactivo", email)
        return api_error(401, "Usuario inactivo")
    except EsAdministradorError:
        logger.warning("Login API bloqueado por rol Administrador email=%s", email)
        return api_error(403, "Los administradores deben ingresar desde la aplicación de administración.")

    token, user_payload = _emitir_token_y_payload(user)
    logger.info("Login API éxito actor_id=%d email=%s rol=%s exp_hours=%d", user.id, user.email, user.rol.nombre,
                current_app.config.get('JWT_EXP_HOURS_COMEDOR', 10) if user.rol.nombre == 'Sector Comedor' else current_app.config.get('JWT_EXP_HOURS', 2))

    return jsonify({
        "status": "success",
        "message": "Autenticación exitosa",
        "token": token,
        "user": user_payload
    }), 200


@autenticacion_api_bp.route('/auth/google', methods=['POST'])
def api_google_login():
    """Autentica con id_token de Google y devuelve JWT.

    Responde 503 si el sitio está en mantenimiento antes de cualquier llamada externa.
    """
    logger = logging.getLogger(__name__)

    # Chequeo mantenimiento antes de cualquier llamada externa
    from src.core.Repository.ajuste_repository import obtener_ajustes
    ajustes = obtener_ajustes()
    if ajustes and ajustes.sitio_deshabilitado:
        return api_error(503, ajustes.mensaje_mantenimiento)

    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or 'id_token' not in datos:
        return api_error(400, "Falta id_token")

    id_token = datos.get('id_token')
    if not isinstance(id_token, str):
        return api_error(400, "id_token debe ser texto")

    client_id = current_app.config.get('GOOGLE_CLIENT_ID', '')
    if not client_id:
        return api_error(500, "GOOGLE_CLIENT_ID no configurado")

    try:
        claims = verificar_id_token(id_token, client_id)
    except TokenGoogleInvalido:
        return api_error(401, "Token de Google inválido o vencido")
    except GoogleNoDisponible:
        return api_error(502, "No se pudo verificar el token con Google")

    email = claims.get('email')
    email_verified = claims.get('email_verified')
    if not email or not email_verified:
        return api_error(403, "Cuenta no registrada. Consultár con algun Administrador.")

    # Búsqueda case-insensitive por email
    from src.core.database import db
    from src.core.models.usuarios import Usuarios
    usuario = db.session.query(Usuarios).filter(func.lower(Usuarios.email) == email.lower()).first()
    if usuario is None:
        return api_error(403, "Cuenta no registrada. Consultár con algun Administrador.")

    # Validar usuario para login
    try:
        _validar_usuario_para_login(usuario)
    except EsAdministradorError:
        logger.warning("Login Google bloqueado por rol Administrador email=%s", email)
        return api_error(403, "Los administradores deben ingresar desde la aplicación de administración.")
    except (UsuarioInactivoError, RolNoPermitidoError):
        logger.warning("Login Google usuario no permitido email=%s", email)
        return api_error(403, "Cuenta no registrada. Consultár con algun Administrador.")

    token, user_payload = _emitir_token_y_payload(usuario)
    logger.info("Login Google éxito actor_id=%d email=%s rol=%s", usuario.id, usuario.email, usuario.rol.nombre)

    return jsonify({
        "status": "success",
        "message": "Autenticación exitosa",
        "token": token,
        "user": user_payload
    }), 200


@autenticacion_api_bp.route('/auth/logout', methods=['POST'])
@token_requerido
def api_logout():
    """Confirma el cierre de sesión; el cliente descarta su token."""
    logger = logging.getLogger(__name__)
    
    logger.info("Logout API actor_id=%s email=%s",
        request.usuario_actual["user_id"], request.usuario_actual["email"])

    return jsonify({
        "status": "success",
        "message": f"Cierre de sesión exitoso para el usuario {request.usuario_actual['email']}."
    }), 200


@autenticacion_api_bp.route('/auth/me', methods=['GET'])
@token_requerido
def api_me():
    """Devuelve los datos del usuario autenticado (401 si fue bloqueado o no existe)."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or not usuario.activo:
        return api_error(401, "Usuario inexistente o bloqueado")

    return jsonify(_build_user_payload(usuario)), 200