import jwt
import logging
from functools import wraps
from datetime import date, datetime, timedelta, timezone
from flask import Blueprint, jsonify, request, current_app

from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
)
from src.core.services.login_service import autenticar_usuario

autenticacion_api_bp = Blueprint('autenticacion_api', __name__, url_prefix='/api/v1')

def _get_secret_key():
    """Obtiene la SECRET_KEY desde la configuración de la app actual."""
    return current_app.config["SECRET_KEY"]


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
                return jsonify({"status": "error", "message": "Formato inválido. Debe ser Bearer <token>"}), 401

        if not token:
            return jsonify({"status": "error", "message": "Falta el token de acceso"}), 401

        try:
            datos = jwt.decode(token, _get_secret_key(), algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return jsonify({"status": "error", "message": "El token ha expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"status": "error", "message": "Token inválido"}), 401

        if datos.get("user_id") is None:
            return jsonify({"status": "error", "message": "Token inválido"}), 401

        usuario = obtener_usuario_por_id(datos["user_id"])
        if usuario is None or not usuario.activo:
            return jsonify({"status": "error", "message": "Usuario inexistente o bloqueado"}), 401

        # Datos vigentes en la base: un cambio de rol o de sector se aplica sin volver a iniciar sesión
        datos["rol"] = usuario.rol.nombre
        datos["rol_id"] = usuario.rol_id
        datos["sector_id"] = usuario.sector_id
        request.usuario_actual = datos

        # Chequeo de mantenimiento DESPUÉS de validar token (401 primero, 503 después)
        from src.core.Repository.ajuste_repository import obtener_ajustes
        ajustes = obtener_ajustes()
        if ajustes and ajustes.sitio_deshabilitado:
            return jsonify({
                "status": "error",
                "message": ajustes.mensaje_mantenimiento
            }), 503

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
                return jsonify({"status": "error", "message": "Rol no encontrado en token"}), 403
            if not rol_tiene_permiso(rol_id, modulo, accion):
                return jsonify({"status": "error", "message": f"Sin permiso {accion} en {modulo}"}), 403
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
    """Autentica con email y contraseña y devuelve un token JWT con vigencia de 2 horas.

    Si el sitio está en mantenimiento (ajustes.sitio_deshabilitado=True), responde 503
    ANTES de validar credenciales.
    """
    logger = logging.getLogger(__name__)

    # Chequeo de mantenimiento ANTES de validar credenciales
    from src.core.Repository.ajuste_repository import obtener_ajustes
    ajustes = obtener_ajustes()
    if ajustes and ajustes.sitio_deshabilitado:
        return jsonify({
            "status": "error",
            "message": ajustes.mensaje_mantenimiento
        }), 503

    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"status": "error", "message": "El cuerpo debe ser un JSON con email y password"}), 400
    email = datos.get("email")
    password = datos.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"status": "error", "message": "email y password son obligatorios y deben ser texto"}), 400

    user = autenticar_usuario(email, password)
    if user is None:
        logger.warning("Login API fallo email=%s motivo=credenciales_invalidas", email)
        return jsonify({"status": "error", "message": "Usuario o contraseña incorrectos"}), 401
    if not user.activo:
        return jsonify({"status": "error", "message": "Usuario inactivo"}), 401
    # La API no usa session. Genera un Token JWT y lo devuelve
    token = jwt.encode({
        "user_id": user.id,
        "email": user.email,
        "rol": user.rol.nombre,
        "rol_id": user.rol_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }, _get_secret_key(), algorithm="HS256")

    logger.info("Login API éxito actor_id=%d email=%s rol=%s", user.id, user.email, user.rol.nombre)

    return jsonify({
        "status": "success",
        "message": "Autenticación exitosa",
        "token": token
    }), 200


@autenticacion_api_bp.route('/auth/logout', methods=['POST'])
@token_requerido
def api_logout():
    """Confirma el cierre de sesión; el cliente descarta su token."""
    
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
        return jsonify({"status": "error", "message": "Usuario inexistente o bloqueado"}), 401

    sector_data = None
    if usuario.sector:
        sector_data = {
            "id": usuario.sector.id, 
            "nombre": usuario.sector.nombre
        }

    return jsonify({
        "id": usuario.id,
        "nombre": usuario.nombre,
        "apellido": usuario.apellido,
        "email": usuario.email,
        "rol": usuario.rol.nombre,
        "sector": sector_data,
    }), 200