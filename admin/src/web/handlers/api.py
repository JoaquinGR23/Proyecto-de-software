import math
from datetime import date, datetime, timedelta, timezone
from functools import wraps
import logging

import jwt
from flask import Blueprint, jsonify, request, current_app
from sqlalchemy.exc import IntegrityError

from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.models.enums import EstadoPedido, TipoComida
from src.core.models.pedido import Pedido
from src.core.models.usuarios import Usuarios
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.Repository.detalle_pedido_repository import listar_detalles_con_persona
from src.core.Repository.menu_repository import listar_tipos_menu
from src.core.Repository.pedido_repository import (
    crear_pedidos_con_detalles,
    eliminar_pedido_con_detalles,
    listar_pedidos_filtrados,
    obtener_comidas_autorizadas,
    obtener_pedido,
    obtener_pedido_por_id,
    reemplazar_detalles_de_pedido,
    fechas_con_pedido,
    totales_de_pedidos,
)
from src.core.Repository.sectores_repository import (
    obtener_sector_por_id,
)
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from src.core.Repository.usuarios_repository import (
    crear_usuario,
    listar_usuarios_busqueda,
    obtener_usuario_por_id,
    editar_usuario,
)
from src.core.services.autorizacion_service import (
    autorizar_pedido,
    listar_autorizaciones,
    obtener_detalle_autorizacion,
    rechazar_pedido,
)
from src.core.services.cupo_service import (
    crear_cupo as service_crear_cupo,
    editar_cupo as service_editar_cupo,
    listar_cupos as service_listar_cupos,
    eliminar_cupo as service_eliminar_cupo,
)
from src.core.services.login_service import autenticar_usuario
from src.core.services.pedido_service import armar_filas_pedido, armar_fechas_pedido
from src.core.services.personal_service import (
    actualizar_personal,
    crear_personal,
    eliminar_o_desactivar_personal,
    listar_personal,
    listar_personal_por_sector,
    obtener_personal_por_id as obtener_por_id,
    resolver_sector_para_busqueda,
)
from src.core.services.resumen_service import (
    resumen_de_autorizaciones,
    resumen_de_entregas,
    resumen_de_pedidos,
)
from src.core.services.sectores_service import listar_sectores_paginado, validar_estado_api
from src.core.services.entrega_service import (
    registrar_entrega_multiple,
    obtener_detalle_entrega,
    listar_entregas_service,
    obtener_resumen_service,
)

from src.core.services.usuario_service import (editar_usuario as service_editar_usuario,
    crear_usuario as service_crear_usuario
)

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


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


@api_bp.route('/status')
def status():
    """Verifica que la API esté activa."""
    return jsonify({"status": "ok", "message": "API de Gestión de Comidas activa"})

# region - AUTH - Endpoints

@api_bp.route('/auth/login', methods=['POST'])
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

    datos = request.get_json() or {}
    email = datos.get("email")
    password = datos.get("password")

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


@api_bp.route('/auth/logout', methods=['POST'])
@token_requerido
def api_logout():
    """Confirma el cierre de sesión; el cliente descarta su token."""
    return jsonify({
        "status": "success",
        "message": f"Cierre de sesión exitoso para el usuario {request.usuario_actual['email']}."
    }), 200


@api_bp.route('/auth/me', methods=['GET'])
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

# endregion - AUTH - Endpoints


# region - USUARIOS - Endpoints

@api_bp.route('/usuarios', methods=['GET'])
@token_requerido
@api_permission_required('usuarios', 'ver')
def listar_usuarios_api():
    """Lista los usuarios del sistema (solo Administrador)."""
   
    pagina = max(request.args.get('page', 1, type=int), 1)
    por_pagina = obtener_items_por_pagina()
    usuarios_paginados, total = listar_usuarios_busqueda({}, pagina_actual=pagina, por_pagina=por_pagina)

    # 3. Recorremos los objetos Usuarios puros que están adentro de usuarios_paginados
    resultado = []
    for u in usuarios_paginados:
        resultado.append({
            "id": u.id,
            "email": u.email,
            "nombre_completo": f"{u.nombre} {u.apellido}",
            "rol_id": u.rol_id
        })

    return jsonify({
        "items": resultado,
        "page": pagina,
        "per_page": por_pagina,
        "total": total,
        "total_pages": math.ceil(total / por_pagina) if total else 1
    }), 200


@api_bp.route('/usuarios', methods=['POST'])
@token_requerido
@api_permission_required('usuarios', 'crear')
def api_crear_usuario():
    """Crea un usuario (solo Administrador)."""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"status": "error", "message": "El cuerpo debe ser un JSON con los datos del usuario"}), 400

    nuevo, errores = service_crear_usuario(datos)
    if errores:
        return jsonify({
            "status": "error",
            "message": "Error de validación en los datos proporcionados.",
            "errors": errores
        }), 400

    return jsonify({
        "status": "success",
        "message": f"Usuario {nuevo.nombre} creado con éxito desde la API.",
        "id": nuevo.id
    }), 201


@api_bp.route('/usuarios/<int:user_id>', methods=['PUT'])
@token_requerido
@api_permission_required('usuarios', 'editar')
def api_editar_usuario(user_id):
    """Edita un usuario existente desde la API (solo Administrador)."""
    
    # 2. Obtención de datos del cuerpo de la petición (JSON)
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"status": "error", "message": "El cuerpo debe ser un JSON con los datos del usuario"}), 400

    #si el usuario no existe, el service devuelve None y un error de validación
    if obtener_usuario_por_id(user_id) is None:
        return jsonify({"status": "error", "message": "Usuario no encontrado."}), 404

    # 3. Llamada al servicio que ya maneja las validaciones y la lógica del sector/NULL
    usuario_actualizado, errores = service_editar_usuario(user_id, datos)

    # 4. Si el servicio devuelve errores de validación, respondemos con un Bad Request (400)
    if errores:
        return jsonify({
            "status": "error",
            "message": "Error de validación en los datos proporcionados.",
            "errors": errores
        }), 400

    # 5. Respuesta exitosa con el estado del usuario modificado
    return jsonify({
        "status": "success",
        "message": f"Usuario {usuario_actualizado.nombre} actualizado con éxito desde la API.",
        "usuario": {
            "id": usuario_actualizado.id,
            "email": usuario_actualizado.email,
            "nombre": usuario_actualizado.nombre,
            "apellido": usuario_actualizado.apellido,
            "rol_id": usuario_actualizado.rol_id,
            "sector_id": usuario_actualizado.sector_id  #devuelve null si quedó vacío
        }
    }), 200

#endregion - USUARIOS - Endpoints

#region - Personal - Endpoints
FILTROS_PERMITIDOS = {'dni', 'nombre', 'sector', 'tipo_personal', 'page', 'activo', 'order_by', 'order_dir'}
# 1. Listar personal 
@api_bp.route('/personal', methods=['GET'])
@token_requerido
@api_permission_required('personal', 'ver')
def listar_personal_api():
    """
    Obtiene la lista paginada de personal en formato JSON.

    Query Params:
        page (int): Número de página (default: 1).
        dni (str): Filtro opcional por DNI.
        nombre (str): Filtro opcional por nombre/apellido.
        sector (int): Filtro opcional por id del sector
        tipo_personal (int): Filtro opcional por id del tipo de personal
        activo (bool): Filtro opcional por activo/inactivo

    Respuestas:
            200 OK: Objeto JSON con los datos de las personas.
            400 Bad Request: Si los filtros son inválidos

    """

    parametros_recibidos = set(request.args.keys())
    parametros_invalidos = parametros_recibidos - FILTROS_PERMITIDOS

    if parametros_invalidos:
        return jsonify({
            "error": f"Filtros no permitidos o inválidos: {', '.join(parametros_invalidos)}"
        }), 400

    # 1. Validar tipos de datos de los parámetros recibidos
    raw_sector = request.args.get('sector')
    raw_tipo_personal = request.args.get('tipo_personal')

    sector_id = request.args.get('sector', type=int)
    tipo_personal_id = request.args.get('tipo_personal', type=int)

    if raw_sector is not None and sector_id is None:
        return jsonify({"error": "El filtro 'sector' debe ser un número entero válido."}), 400

    if raw_tipo_personal is not None and tipo_personal_id is None:
        return jsonify({"error": "El filtro 'tipo_personal' debe ser un número entero válido."}), 400

    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)
    order_by = request.args.get('order_by', 'nombre')  # ej. 'nombre', 'apellido', 'created_at'
    order_dir = request.args.get('order_dir', 'asc')   # 'asc' o 'desc'

    if dni is not None and not dni.isdigit():
        return jsonify({"error": "El filtro 'dni' debe contener solo números."}), 400

    # --- Manejo del filtro 'activo' por defecto ---
    raw_activo = request.args.get('activo')
    if raw_activo is not None:
        activo = raw_activo.lower() in ['true', '1', 'yes']
    else:
        activo = True

    # --- Paginación ---
    pagina = max(request.args.get('page', 1, type=int), 1)

    por_pagina = obtener_items_por_pagina()

    # 2. Resolver sector y rol de Jefe de Servicio mediante el Service
    sector_id, es_jefe_servicio = resolver_sector_para_busqueda(
        usuario_actual=request.usuario_actual,
        sector_id_solicitado=sector_id
    )

    # 3. Llamada al servicio/repositorio
    personal_paginado, total = listar_personal(
        pagina_actual=pagina,
        por_pagina=por_pagina,
        dni=dni,
        nombre_o_apellido=nombre,
        sector_id=sector_id,
        tipo_personal_id=tipo_personal_id,
        activo=activo,
        es_jefe_servicio=es_jefe_servicio,
        order_by=order_by,
        order_dir=order_dir
    )

    # 4. Formatear la respuesta JSON
    resultado = []
    for p in personal_paginado:
        resultado.append({
            "id": p.id,
            "dni": p.dni,
            "nombre": p.nombre,
            "apellido": p.apellido,
            "nombre_completo": f"{p.nombre} {p.apellido}",
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "sector": p.sector.nombre if p.sector else "Residente",
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        })

    return jsonify({
        "data": resultado,
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": math.ceil(total / por_pagina) if total else 1
        }
    }), 200

# 2. Detalle de una persona por ID

@api_bp.route('/personal/<int:person_id>', methods=['GET'])
@token_requerido
@api_permission_required('personal', 'ver')
def obtener_persona_api(person_id):
    """
    Obtiene los detalles de un integrante del personal por su ID.

    Parámetros de URL:
        person_id (int): Identificador único de la persona.

    Respuestas:
        200 OK: Objeto JSON con los datos de la persona.
        403 Forbidden: Si el usuario no tiene permisos sobre el sector de la persona.
        404 Not Found: Si no existe una persona con el ID especificado.
    """

    persona, error = obtener_por_id(person_id, request.usuario_actual)

    if error == "not_found":
        return jsonify({"error": "Persona no encontrada"}), 404

    if error == "forbidden":
        return jsonify({
            "error": "No tiene permisos para acceder a la información de personal de otro sector."
        }), 403

    resultado = {
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "tipo_personal_id": persona.tipo_personal_id,
        "tipo_personal": persona.tipo_personal.nombre if persona.tipo_personal else None,
        "sector_id": persona.sector_id,
        "sector": persona.sector.nombre if persona.sector else "Residente",
        "tipo_menu_id": persona.tipo_menu_id,
        "tipo_menu": persona.tipo_menu.nombre if persona.tipo_menu else None,
        "activo": persona.activo
    }
    return jsonify(resultado), 200

# 3. Crear una nueva persona


@api_bp.route('/personal', methods=['POST'])
@token_requerido
@api_permission_required('personal', 'crear')
def crear_persona_api():
    """
    Crea un nuevo integrante del personal a partir de un JSON.

    Payload JSON esperable:
        { "dni": "12345678", "nombre": "Juan", "apellido": "Pérez", "tipo_personal_id": 1, "tipo_menu_id": 2, "sector_id": 2 }

    Respuestas:
        201 Created: JSON con la persona creada.
        400 Bad Request: si faltan datos obligatorios o alguno de los datos es inválido
        409 Conflict: si ya existe una persona con el mismo DNI
        403 Forbidden: si un Jefe de Servicio intenta crear personal fuera de su sector o una persona de tipo Residente
    """

    data = request.get_json() or {}

    # Llamada al servicio pasando la data y el usuario autenticado
    exito, persona, errores = crear_personal(data, request.usuario_actual)

    if not exito:
        # 1. Permisos insuficientes (Jefe de Servicio intentando crear Residentes o en otro sector)
        if "permisos" in errores:
            return jsonify({
                "error": "Permisos insuficientes",
                "mensaje": errores["permisos"]
            }), 403

        # 2. Conflicto por DNI existente
        if "dni_existente" in errores:
            return jsonify({
                "error": "Conflicto de datos",
                "detalles": errores
            }), 409

        # 3. Errores de validación de campos
        return jsonify({
            "error": "Error de validación",
            "detalles": errores
        }), 400

    # Respuesta exitosa
    resultado = {
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "nombre_completo": f"{persona.nombre} {persona.apellido}",
        "tipo_personal_id": persona.tipo_personal_id,
        "tipo_personal": persona.tipo_personal.nombre if persona.tipo_personal else None,
        "sector_id": persona.sector_id,
        "sector": persona.sector.nombre if persona.sector else "Residente",
        "tipo_menu_id": persona.tipo_menu_id,
        "tipo_menu": persona.tipo_menu.nombre if persona.tipo_menu else None,
        "activo": persona.activo
    }

    return jsonify(resultado), 201

# 4. Editar una persona existente


@api_bp.route('/personal/<int:person_id>', methods=['PUT'])
@token_requerido
@api_permission_required('personal', 'editar')
def editar_persona_api(person_id):
    """
        Actualiza la información de una persona del personal

        Parámetros de URL:
        person_id (int): Identificador único de la persona a modificar.

        Respuestas:
        200 OK: Objeto JSON con los datos actualizados de la persona.
        400 Bad Request:  si los datos ingresados son inválidos
        403 Forbidden: si un Jefe de Servicio intenta modificar una persona que no pertenece a su sector o una persona de tipo Residente
        404 Not Found: Si no se encuentra la persona con el ID indicado.
        409 Conflict: si el DNI ingresado corresponde a otra persona.
    """

    data = request.get_json() or {}

    # Delegamos la verificación de existencia, permisos y actualización al servicio
    exito, persona_act, errores = actualizar_personal(person_id, data, request.usuario_actual)

    if not exito:
        # 1. No encontrada
        if "not_found" in errores:
            return jsonify({"error": errores["not_found"]}), 404

        # 2. Permisos insuficientes (intentó editar residente, persona ajena o modificar sector)
        if "permisos" in errores:
            return jsonify({
                "error": "Permisos insuficientes",
                "mensaje": errores["permisos"]
            }), 403

        # 3. Conflicto por DNI existente
        if "dni_existente" in errores:
            return jsonify({
                "error": "Conflicto de datos",
                "detalles": errores
            }), 409

        # 4. Datos de entrada inválidos
        return jsonify({
            "error": "Datos de entrada inválidos",
            "detalles": errores
        }), 400

    # Respuesta exitosa
    resultado = {
        "id": persona_act.id,
        "dni": persona_act.dni,
        "nombre": persona_act.nombre,
        "apellido": persona_act.apellido,
        "nombre_completo": f"{persona_act.nombre} {persona_act.apellido}",
        "tipo_personal_id": persona_act.tipo_personal_id,
        "tipo_personal": persona_act.tipo_personal.nombre if persona_act.tipo_personal else None,
        "sector_id": persona_act.sector_id,
        "sector": persona_act.sector.nombre if persona_act.sector else "Residente",
        "tipo_menu_id": persona_act.tipo_menu_id,
        "tipo_menu": persona_act.tipo_menu.nombre if persona_act.tipo_menu else None,
        "activo": persona_act.activo
    }

    return jsonify(resultado), 200

# 5. Eliminar / Desactivar según reglas del dominio


@api_bp.route('/personal/<int:person_id>', methods=['DELETE'])
@token_requerido
@api_permission_required('personal', 'eliminar')
def eliminar_persona_api(person_id):
    """
    Elimina una persona del personal (física o lógicamente según su historial).

    Realiza una eliminación física si la persona no registra pedidos asociados.
    Si posee registros previos, realiza una eliminación lógica marcándola como inactiva (activo=False).

    Parámetros de URL:
        person_id (int): Identificador único de la persona a eliminar.

    Respuestas:
        200 OK: JSON informando si el registro fue eliminado físicamente o desactivado lógicamente.
        403 Forbidden: Si el usuario no tiene permisos para eliminar personal de ese sector/tipo.
        404 Not Found: Si no existe una persona con el ID indicado.
    """

    exito, accion, mensaje = eliminar_o_desactivar_personal(person_id, request.usuario_actual)

    if not exito:
        if accion == "not_found":
            return jsonify({
                "error": "Recurso no encontrado",
                "mensaje": mensaje
            }), 404

        if accion == "forbidden":
            return jsonify({
                "error": "Permisos insuficientes",
                "mensaje": mensaje
            }), 403

    return jsonify({"mensaje": mensaje, "accion": accion}), 200


def _sector_a_dict(sector, completo=False):
    """Serializa un sector para la API; con completo=True suma fechas de alta y modificación."""
    datos = {
        "id": sector.id,
        "nombre": sector.nombre,
        "descripcion": sector.descripcion,
        "estado": "activo" if sector.activo else "inactivo",
    }
    if completo:
        datos["creado"] = sector.created_at.isoformat() if sector.created_at else None
        datos["modificado"] = sector.updated_at.isoformat() if sector.updated_at else None
    return datos

# Sectores


@api_bp.route('/sectors', methods=['GET'])
@token_requerido
@api_permission_required('sectores', 'ver')
def listar_sectores_api():
    """Lista sectores paginados. Parámetros: estado=activo (por defecto) | todos y page."""
    estado, errores = validar_estado_api(request.args.get('estado'))
    if errores:
        return jsonify({
            "error": "Error de validación",
            "mensaje": errores["estado"]
        }), 400

    pagina = max(request.args.get('page', 1, type=int) or 1, 1)
    sectores, paginacion = listar_sectores_paginado(estado, pagina)
    return jsonify({
        "data": [_sector_a_dict(s) for s in sectores],
        "pagination": paginacion,
    }), 200


@api_bp.route('/sectors/<int:sector_id>', methods=['GET'])
@token_requerido
@api_permission_required('sectores', 'ver')
def obtener_sector_api(sector_id):
    """Devuelve un sector por id (incluye inactivos). 404 si no existe."""
    sector = obtener_sector_por_id(sector_id)
    if not sector:
        return jsonify({
            "error": "Recurso no encontrado",
            "mensaje": f"No existe un sector con ID {sector_id}."
        }), 404
    return jsonify({"data": _sector_a_dict(sector, completo=True)}), 200


@api_bp.route('/sectores/<int:sector_id>/personal', methods=['GET'])
@token_requerido
@api_permission_required('personal', 'ver')
def listar_personal_por_sector_api(sector_id):
    """
    Obtiene la lista paginada del personal activo asignado a un sector específico.

    Parámetros de URL:
        sector_id (int): Identificador único del sector a consultar.

    Query Params:
        page (int): Número de página (default: 1).
        fecha (str): Fecha de creación (default: fecha actual)

    Respuestas:
        200 OK: JSON con los datos del sector, la lista de personal activo y datos de paginación.
        403 Forbidden: Si un Jefe de Servicio intenta listar el personal de un sector ajeno.
        404 Not Found: Si el sector especificado no existe.
    """

    # 1. Procesar parámetros de query para la fecha (si se recibe)
    fecha_str = request.args.get('fecha')
    if fecha_str:
        try:
            fecha_consulta = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        except ValueError:
            return jsonify({
                "error": "Error de validación",
                "mensaje": "El formato de la fecha debe ser YYYY-MM-DD."
            }), 400
    else:
        fecha_consulta = date.today()

    # Parámetros de paginación
    pagina = max(request.args.get('page', 1, type=int), 1)

    por_pagina = obtener_items_por_pagina()

    # 2. Delegar consulta y control de permisos al Service
    exito, tipo_error, resultado = listar_personal_por_sector(
        sector_id=sector_id,
        usuario_actual=request.usuario_actual,
        pagina_actual=pagina,
        por_pagina=por_pagina,
        fecha_consulta=fecha_consulta
    )

    if not exito:
        if tipo_error == "not_found":
            return jsonify({
                "error": "Recurso no encontrado",
                "mensaje": resultado
            }), 404

        if tipo_error == "forbidden":
            return jsonify({
                "error": "Permisos insuficientes",
                "mensaje": resultado
            }), 403

    # 3. Formatear la respuesta
    sector = resultado["sector"]
    personal_paginado = resultado["personal_paginado"]
    total = resultado["total"]

    personal_lista = []
    for p in personal_paginado:
        personal_lista.append({
            "id": p.id,
            "dni": p.dni,
            "nombre": p.nombre,
            "apellido": p.apellido,
            "nombre_completo": f"{p.nombre} {p.apellido}",
            "tipo_personal_id": p.tipo_personal_id,
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "sector_id": p.sector_id,
            "sector": p.sector.nombre if p.sector else None,
            "tipo_menu_id": p.tipo_menu_id,
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        })

    return jsonify({
        "sector_id": sector_id,
        "sector_nombre": sector.nombre,
        "fecha": fecha_consulta.strftime("%Y-%m-%d"),
        "data": personal_lista,
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": math.ceil(total / por_pagina) if total else 1
        }
    }), 200


@api_bp.route('/authorized-meals', methods=['GET'])
@token_requerido
@api_permission_required('comidas-autorizadas', 'ver')
def consultar_comidas_autorizadas_api():
    """
    Consulta el listado de comidas autorizadas/pedidas aplicando filtros opcionales.

    Query Params:
        fecha (str): Fecha de la comida en formato YYYY-MM-DD.
        dni (str): DNI del integrante del personal.
        nombre (str): Nombre o apellido del integrante del personal.
        sector (int): ID del sector a filtrar.
        tipo_comida (str): Tipo de comida.

    Respuestas:
        200 OK: Lista JSON con el detalle de las comidas autorizadas, personas y menús.
        400 Bad Request: si no se envía ningún filtro
    """

    # 1. Captura de parámetros HTTP
    fecha = request.args.get('fecha', type=str)
    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)
    sector_id = request.args.get('sector', type=int)
    tipo_comida = request.args.get('tipo_comida', type=str)

    # 2. Delegación a la capa de negocio/repositorio
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        fecha=fecha,
        dni=dni,
        nombre=nombre,
        sector_id=sector_id,
        tipo_comida=tipo_comida
    )

    if not exito:
        return jsonify({"error": mensaje_error}), 400

    # 3. Formateo de respuesta JSON
    respuesta = [
        {
            "detalle_id": detalle.id,
            "pedido_id": pedido.id,
            "fecha": pedido.fecha.isoformat(),
            "persona": {
                "id": persona.id,
                "dni": persona.dni,
                "nombre_completo": f"{persona.nombre} {persona.apellido}",
                "sector": sector.nombre if sector else "Sin Sector"
            },
            "comida": {
                "tipo_comida": detalle.tipo_comida,
                "tipo_menu": tipo_menu.nombre,
                "condicion": detalle.condicion
            },
            "entregado": getattr(detalle, 'entregado', False)
        }
        for detalle, pedido, persona, sector, tipo_menu in resultados
    ]

    return jsonify(respuesta), 200


@api_bp.route('/authorized-meals/<int:person_id>', methods=['GET'])
@token_requerido
@api_permission_required('comidas-autorizadas', 'ver')
def consultar_comidas_autorizadas_persona_api(person_id):
    """
    Obtiene el historial de comidas autorizadas para una persona específica.

    Parámetros de URL:
        person_id (int): Identificador único de la persona.

    Query Params:
        fecha (str): Fecha específica a consultar (default: fecha actual)

    Respuestas:
        200 OK: Lista JSON con las comidas asociadas a la persona.
        404 Not Found: Si no se encuentra la persona con el ID especificado.
    """

    # 1. Validar que la persona existe
    persona, error = obtener_por_id(person_id, request.usuario_actual)
    if error == "forbidden":
        return jsonify({"error": "No tiene permisos sobre esta persona"}), 403
    if not persona:
        return jsonify({"error": f"Persona con ID {person_id} no encontrada"}), 404

    # 2. Fecha por defecto: Hoy (YYYY-MM-DD)
    fecha_param = request.args.get('fecha', type=str)
    if not fecha_param:
        fecha_param = date.today().isoformat()

    # 3. Reutilizamos la función del repositorio pasando person_id y fecha
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        person_id=person_id,
        fecha=fecha_param
    )

    if not exito:
        return jsonify({"error": mensaje_error}), 400

    # 4. Estructurar respuesta para la persona en esa fecha
    comidas = []
    for detalle, pedido, persona_obj, sector, tipo_menu in resultados:
        comidas.append({
            "detalle_id": detalle.id,
            "pedido_id": pedido.id,
            "tipo_comida": detalle.tipo_comida,
            "tipo_menu": tipo_menu.nombre,
            "condicion": detalle.condicion,
            "entregado": getattr(detalle, 'entregado', False)
        })

    respuesta = {
        "fecha": fecha_param,
        "persona": {
            "id": persona.id,
            "dni": persona.dni,
            "nombre_completo": f"{persona.nombre} {persona.apellido}",
            "sector": persona.sector.nombre if persona.sector else "Sin Sector"
        },
        "comidas_autorizadas": comidas
    }

    return jsonify(respuesta), 200


@api_bp.route('/menu-types', methods=['GET'])
@token_requerido
def listar_tipos_menu_api():
    """ Lista todos los tipos de menú """

    tipos_menu = listar_tipos_menu()

    resultado = [
        {
            "id": tm.id,
            "nombre": tm.nombre
        }
        for tm in tipos_menu
    ]

    return jsonify(resultado), 200


@api_bp.route('/personal-types', methods=['GET'])
@token_requerido
def listar_tipos_personal_api():
    """ Lista todos los tipos de personal """

    tipos = listar_tipos_personal()

    resultado = [
        {
            "id": tp.id,
            "nombre": tp.nombre
        }
        for tp in tipos
    ]

    return jsonify(resultado), 200
# endregion - Personal - Endpoints
# region - Requests de PEDIDOS


@api_bp.route('/requests', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'crear')
def api_crear_pedido():
    """Crea pedidos nominados para el sector del Jefe de Servicio autenticado.

    Con periodicidad semanal o mensual crea un pedido por cada día libre del
    rango; los días en que el sector ya tenía pedido se informan como omitidos.
    """
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para realizar pedidos"}), 400

    sector = obtener_sector_por_id(usuario.sector_id)
    if sector is None or not sector.activo:
        return jsonify({"status": "error", "message": "El sector asignado está inactivo y no admite nuevos pedidos"}), 400

    datos = request.get_json() or {}

    fechas, mensaje = armar_fechas_pedido(datos)
    if mensaje:
        return jsonify({"status": "error", "message": mensaje}), 400

    comidas = datos.get("comidas")
    if not comidas:
        return jsonify({"status": "error", "message": "Falta el detalle de comidas"}), 400

    ocupadas = fechas_con_pedido(usuario.sector_id, fechas)
    libres = [f for f in fechas if f not in ocupadas]
    omitidos = [f.isoformat() for f in fechas if f in ocupadas]
    if not libres:
        return jsonify({
            "status": "error",
            "message": "Su sector ya tiene un pedido para todas las fechas indicadas",
            "omitidos": omitidos,
        }), 409

    lotes = []
    for fecha in libres:
        # Cada pedido necesita sus propias filas de detalle
        filas, mensaje = armar_filas_pedido(comidas, usuario)
        if mensaje:
            return jsonify({"status": "error", "message": mensaje}), 400
        pedido = Pedido(
            sector_id=usuario.sector_id,
            fecha=fecha,
            estado=EstadoPedido.confirmado.value,
            creado_por=usuario.id,
        )
        lotes.append((pedido, filas))

    try:
        crear_pedidos_con_detalles(lotes)
    except IntegrityError:
        return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para alguna de las fechas indicadas"}), 409

    return jsonify({
        "status": "success",
        "message": f"Se crearon {len(lotes)} pedido(s)",
        "creados": [
            {"id": p.id, "fecha": p.fecha.isoformat(), "estado": p.estado, "total_detalles": len(filas)}
            for p, filas in lotes
        ],
        "omitidos": omitidos,
    }), 201

@api_bp.route('/requests/<int:request_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_obtener_pedido(request_id):
    """Devuelve el detalle de un pedido del sector del Jefe de Servicio."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a su sector"}), 403

    comidas = {}                 # personas por comida (lo pedido)
    totales_pedidos = {}         # cantidad por comida y tipo de menú
    totales_autorizados = {}     # lo mismo, solo lo autorizado

    for d, persona in listar_detalles_con_persona(pedido.id):
        comidas.setdefault(d.tipo_comida, []).append({
            "persona_id": persona.id,
            "nombre": persona.nombre,
            "apellido": persona.apellido,
            "dni": persona.dni,
            "tipo_menu_id": d.tipo_menu_id,
            "condicion": d.condicion,
        })

        menu = str(d.tipo_menu_id)
        por_menu = totales_pedidos.setdefault(d.tipo_comida, {})
        por_menu[menu] = por_menu.get(menu, 0) + 1

        if d.autorizado:
            por_menu_aut = totales_autorizados.setdefault(d.tipo_comida, {})
            por_menu_aut[menu] = por_menu_aut.get(menu, 0) + 1

    respuesta = {
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "comidas": comidas,
        "totales_pedidos": totales_pedidos,
    }

    # Solo si Alimentación ya lo revisó, se agrega lo autorizado (aparte, sin mezclar)
    if pedido.estado != EstadoPedido.confirmado.value:
        respuesta["totales_autorizados"] = totales_autorizados

    return jsonify(respuesta), 200


@api_bp.route('/requests/<int:request_id>', methods=['PUT'])
@token_requerido
@api_permission_required('pedidos', 'editar')
def api_modificar_pedido(request_id):
    """Modifica un pedido en estado confirmado y recalcula Regular/Excepción."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)

    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a tu sector"}), 403
    if pedido.estado != EstadoPedido.confirmado.value:
        return jsonify({"status": "error", "message": "Solo se puede modificar un pedido pendiente de revisión"}), 409

    datos = request.get_json() or {}
    comidas = datos.get("comidas")
    if not comidas:
        return jsonify({"status": "error", "message": "Falta el detalle de comidas"}), 400
    nueva_fecha = pedido.fecha

    if datos.get("fecha"):
        try:
            nueva_fecha = date.fromisoformat(datos["fecha"])
        except (ValueError, TypeError):
            return jsonify({"status": "error", "message": "La fecha debe tener formato AAAA-MM-DD"}), 400
        if nueva_fecha != pedido.fecha and nueva_fecha < date.today():
            return jsonify({"status": "error", "message": "No se puede mover un pedido a una fecha pasada"}), 400
        existente = obtener_pedido(usuario.sector_id, nueva_fecha)
        if existente and existente.id != pedido.id:
            return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para esa fecha"}), 409
    filas, mensaje = armar_filas_pedido(comidas, usuario)
    if mensaje:
        return jsonify({"status": "error", "message": mensaje}), 400
    pedido.fecha = nueva_fecha
    reemplazar_detalles_de_pedido(pedido, filas)

    return jsonify({
        "status": "success",
        "message": "Pedido modificado con éxito",
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "total_detalles": len(filas)
    }), 200


@api_bp.route('/requests/<int:request_id>', methods=['DELETE'])
@token_requerido
@api_permission_required('pedidos', 'eliminar')
def api_eliminar_pedido(request_id):
    """Elimina un pedido en estado confirmado."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a su sector"}), 403
    if pedido.estado != EstadoPedido.confirmado.value:
        return jsonify({"status": "error", "message": "Solo se puede eliminar un pedido pendiente de revisión"}), 409

    eliminar_pedido_con_detalles(pedido)
    return "", 204


@api_bp.route('/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_listar_pedidos():
    """Lista los pedidos del sector del Jefe de Servicio con filtros y paginación."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para consultar pedidos"}), 400

    filtros = {}
    try:
        if request.args.get("fecha_desde"):
            filtros["fecha_desde"] = date.fromisoformat(request.args["fecha_desde"])
        if request.args.get("fecha_hasta"):
            filtros["fecha_hasta"] = date.fromisoformat(request.args["fecha_hasta"])
    except ValueError:
        return jsonify({"status": "error", "message": "Las fechas deben tener formato AAAA-MM-DD"}), 400

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return jsonify({"status": "error", "message": f"Estado inválido: {estado}"}), 400
        filtros["estado"] = estado

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    pagina = max(request.args.get("page", 1, type=int), 1)
    por_pagina = obtener_items_por_pagina()

    pedidos, total = listar_pedidos_filtrados(usuario.sector_id, filtros, pagina, por_pagina)

    # {pedido_id: {comida: {menu: cantidad}}}
    totales = {}
    for pedido_id, comida, menu, cantidad in totales_de_pedidos([p.id for p in pedidos], filtros):
        totales.setdefault(pedido_id, {}).setdefault(comida, {})[str(menu)] = cantidad

    return jsonify({
        "data": [{
            "id": p.id,
            "fecha": p.fecha.isoformat(),
            "estado": p.estado,
            "totales_pedidos": totales.get(p.id, {})
        } for p in pedidos],
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": math.ceil(total / por_pagina) if total else 1
        }
    }), 200
# endregion - Requests de PEDIDOS
# region - AUTORIZACIONES - Endpoints


@api_bp.route('/authorizations', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_listar_autorizaciones():
    """Lista pedidos de todos los sectores para autorización (Servicio de Alimentación)."""
    filtros = {}
    try:
        if request.args.get("fecha_desde"):
            filtros["fecha_desde"] = date.fromisoformat(request.args["fecha_desde"])
        if request.args.get("fecha_hasta"):
            filtros["fecha_hasta"] = date.fromisoformat(request.args["fecha_hasta"])
    except ValueError:
        return jsonify({"status": "error", "message": "Las fechas deben tener formato AAAA-MM-DD"}), 400

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return jsonify({"status": "error", "message": f"Estado inválido: {estado}"}), 400
        filtros["estado"] = estado

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    sector_id = request.args.get("sector_id", type=int)
    if sector_id:
        filtros["sector_id"] = sector_id

    pagina = max(request.args.get("page", 1, type=int), 1)

    data, errores = listar_autorizaciones(filtros, pagina)
    if errores:
        return jsonify({"status": "error", "message": errores[0]}), 400

    return jsonify(data), 200


@api_bp.route('/authorizations/<int:auth_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_obtener_autorizacion(auth_id):
    """Detalle completo de un pedido para autorización (Servicio de Alimentación)."""
    data, errores = obtener_detalle_autorizacion(auth_id)
    if errores:
        if "no existe" in errores[0].lower():
            return jsonify({"status": "error", "message": errores[0]}), 404
        return jsonify({"status": "error", "message": errores[0]}), 400
    return jsonify(data), 200


@api_bp.route('/authorizations/<int:auth_id>', methods=['PUT'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_autorizar_pedido(auth_id):
    """Autoriza un pedido completo (Servicio de Alimentación)."""
    datos = request.get_json()
    if datos is None:
        return jsonify({"status": "error", "message": "Body JSON obligatorio"}), 400

    solicitudes = datos.get("solicitudes")
    if not isinstance(solicitudes, list):
        return jsonify({"status": "error", "message": "El campo 'solicitudes' debe ser una lista"}), 400

    usuario_id = request.usuario_actual["user_id"]
    data, errores = autorizar_pedido(auth_id, solicitudes, usuario_id)
    if errores:
        msg = errores[0]
        if "no existe" in msg.lower():
            return jsonify({"status": "error", "message": msg}), 404
        if "confirmado" in msg.lower() or "conflicto" in msg.lower():
            return jsonify({"status": "error", "message": msg}), 409
        return jsonify({"status": "error", "message": msg}), 400

    return jsonify({"status": "success", "data": data}), 200


@api_bp.route('/authorizations/<int:auth_id>/reject', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_rechazar_pedido(auth_id):
    """Rechaza un pedido completo (Servicio de Alimentación)."""
    datos = request.get_json() or {}
    motivo_rechazo = datos.get("motivo_rechazo")

    usuario_id = request.usuario_actual["user_id"]
    data, errores = rechazar_pedido(auth_id, motivo_rechazo, usuario_id)
    if errores:
        msg = errores[0]
        if "no existe" in msg.lower():
            return jsonify({"status": "error", "message": msg}), 404
        if "confirmado" in msg.lower():
            return jsonify({"status": "error", "message": msg}), 409
        return jsonify({"status": "error", "message": msg}), 400

    return jsonify({"status": "success", "data": data}), 200

# endregion - AUTORIZACIONES - Endpoints

# region - RESÚMENES - Endpoints


@api_bp.route('/summaries/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_resumen_pedidos():
    """Resumen de comidas pedidas. Jefe de Servicio: limitado a su propio sector."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None:
        return jsonify({"status": "error", "message": "Usuario no encontrado"}), 401

    sector_forzado = None
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        if usuario.sector_id is None:
            return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para consultar resúmenes"}), 400
        sector_forzado = usuario.sector_id

    resultado, errores = resumen_de_pedidos(request.args, sector_forzado)
    if errores:
        return jsonify({"status": "error", "message": "Parámetros inválidos", "errors": errores}), 400
    return jsonify(resultado), 200


@api_bp.route('/summaries/authorizations', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_resumen_autorizaciones():
    """Resumen de comidas pedidas vs. autorizadas, con la diferencia (Servicio de Alimentación)."""
    resultado, errores = resumen_de_autorizaciones(request.args)
    if errores:
        return jsonify({"status": "error", "message": "Parámetros inválidos", "errors": errores}), 400
    return jsonify(resultado), 200


@api_bp.route('/summaries/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_resumen_entregas():
    """Resumen de comidas autorizadas vs. entregadas, con la diferencia (Servicio de Alimentación)."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Resumen entregas consultado por usuario {request.usuario_actual.get('user_id')}")
    resultado, errores = resumen_de_entregas(request.args)
    if errores:
        return jsonify({"status": "error", "message": "Parámetros inválidos", "errors": errores}), 400
    return jsonify(resultado), 200

# endregion - RESÚMENES

# region - QUOTAS (CUPOS) ENDPOINTS


def _serializar_cupo(cupo):
    """Convierte un cupo en un diccionario listo para devolver como JSON."""
    return {
        "id": cupo.id,
        "sector_id": cupo.sector_id,
        "sector_nombre": cupo.sector.nombre if cupo.sector else None,
        "tipo_comida": cupo.tipo_comida,
        "cantidad": cupo.cantidad,
        "created_at": cupo.created_at.isoformat() if cupo.created_at else None,
        "updated_at": cupo.updated_at.isoformat() if cupo.updated_at else None,
    }


def _aplicar_filtro_sector(filtros: dict, usuario_actual: dict) -> dict:
    """Aplica filtro de sector según rol. Jefe de Servicio: solo su sector (o lista vacía si no tiene)."""
    rol = usuario_actual.get("rol")
    if rol == "Jefe de Servicio":
        sector_id = usuario_actual.get("sector_id")
        if sector_id is None:
            # Sin sector asignado: lista vacía (no devuelve todos)
            filtros["sector_id"] = -1
        else:
            filtros["sector_id"] = sector_id
    # Servicio de Alimentación y Administrador: ven todos (sin filtro extra)
    # Sector Comedor: ve todos (solo lectura)
    return filtros


@api_bp.route('/quotas', methods=['GET'])
@token_requerido
@api_permission_required('cupos', 'ver')
def listar_quotas():
    """Listado de cupos con filtros y paginación."""
    # Query params - leer en bruto para validar
    sector_id_raw = request.args.get('sector_id')
    tipo_comida = request.args.get('tipo_comida', type=str)
    page_raw = request.args.get('page')
    sort = request.args.get('sort', 'sector', type=str)
    order = request.args.get('order', 'asc', type=str)

    # Validar parámetros de listado (sort, order, page)
    from src.core.services.cupo_validaciones import validar_parametros_listado_quotas, validar_page
    errores = validar_parametros_listado_quotas({
        "sort": sort,
        "order": order,
        "page": page_raw
    })
    if errores:
        return jsonify({"status": "error", "message": errores[0].mensaje}), 400

    page, _ = validar_page(page_raw)

    filtros = {}
    # Validar sector_id si viene: debe ser entero válido
    if sector_id_raw is not None:
        try:
            sector_id = int(sector_id_raw)
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "El parámetro sector_id debe ser un entero."}), 400
        filtros['sector_id'] = sector_id
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros['tipo_comida'] = tipo_comida
    filtros['sort'] = sort
    filtros['order'] = order

    # Jefe de Servicio: si manda sector_id distinto al propio -> 403
    # Si no manda sector_id, se usa el suyo (o lista vacía si no tiene)
    rol = request.usuario_actual.get("rol")
    if rol == "Jefe de Servicio":
        sector_usuario = request.usuario_actual.get("sector_id")
        sector_solicitado = filtros.get('sector_id')
        if sector_solicitado is not None:
            if sector_usuario is None or sector_solicitado != sector_usuario:
                return jsonify({"status": "error", "message": "No tiene permiso para consultar cupos de otro sector."}), 403
        # Si no manda sector_id, _aplicar_filtro_sector pondrá el suyo (o -1 si no tiene)

    # Aplicar filtro por rol (incluye lógica de Jefe de Servicio)
    filtros = _aplicar_filtro_sector(filtros, request.usuario_actual)

    cupos, total, pagina_actual, total_paginas = service_listar_cupos(filtros, page)

    resultado = [_serializar_cupo(c) for c in cupos]

    return jsonify({
        "data": resultado,
        "pagination": {
            "page": pagina_actual,
            "per_page": obtener_items_por_pagina(),
            "total": total,
            "total_pages": total_paginas
        }
    }), 200


@api_bp.route('/quotas/<int:cupo_id>', methods=['GET'])
@token_requerido
@api_permission_required('cupos', 'ver')
def obtener_quota(cupo_id):
    """Detalle de un cupo por ID."""
    from src.core.Repository.cupo_repository import obtener_cupo_por_id
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return jsonify({"status": "error", "message": "Cupo no encontrado"}), 404

    # Jefe de Servicio: solo su sector
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        sector_id = request.usuario_actual.get("sector_id")
        if sector_id is None or cupo.sector_id != sector_id:
            return jsonify({"status": "error", "message": "No tiene permiso para ver este cupo"}), 403

    return jsonify({"data": _serializar_cupo(cupo)}), 200


@api_bp.route('/quotas', methods=['POST'])
@token_requerido
@api_permission_required('cupos', 'crear')
def crear_quota():
    """Crear un nuevo cupo."""
    logger = logging.getLogger(__name__)
    actor_id = request.usuario_actual.get("user_id")
    actor_email = request.usuario_actual.get("email")

    datos = request.get_json() or {}

    # Validaciones básicas de campos requeridos
    for campo in ("sector_id", "tipo_comida", "cantidad"):
        if campo not in datos:
            return jsonify({"status": "error", "message": f"Campo requerido: {campo}"}), 400

    # Delegar validaciones al servicio (usa módulo de validaciones aparte)
    cupo_creado, errores = service_crear_cupo(datos)

    if errores:
        # Detectar error de unicidad -> 409
        if any(e.codigo == "unicidad" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 409
        # Sector inexistente o inactivo -> 400
        return jsonify({"status": "error", "message": errores[0].mensaje}), 400

    logger.info(
        "Crear cupo API actor_id=%s actor_email=%s cupo_id=%d sector_id=%d tipo_comida=%s cantidad=%d",
        actor_id, actor_email, cupo_creado.id, cupo_creado.sector_id, cupo_creado.tipo_comida, cupo_creado.cantidad
    )

    return jsonify({"data": _serializar_cupo(cupo_creado)}), 201


@api_bp.route('/quotas/<int:cupo_id>', methods=['PUT'])
@token_requerido
@api_permission_required('cupos', 'editar')
def actualizar_quota(cupo_id):
    """Actualizar un cupo existente. Requiere los mismos campos que la creación."""
    logger = logging.getLogger(__name__)
    actor_id = request.usuario_actual.get("user_id")
    actor_email = request.usuario_actual.get("email")

    from src.core.Repository.cupo_repository import obtener_cupo_por_id

    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return jsonify({"status": "error", "message": "Cupo no encontrado"}), 404

    # Jefe de Servicio: no puede editar
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        return jsonify({"status": "error", "message": "No tiene permiso para editar cupos"}), 403

    datos = request.get_json() or {}
    if not datos:
        return jsonify({"status": "error", "message": "Sin datos para actualizar"}), 400

    # Exigir los mismos campos que la creación
    for campo in ("sector_id", "tipo_comida", "cantidad"):
        if campo not in datos:
            return jsonify({"status": "error", "message": f"Campo requerido: {campo}"}), 400

    # Delegar validaciones al servicio (usa módulo de validaciones aparte)
    cupo_actualizado, errores = service_editar_cupo(cupo_id, datos)

    if errores:
        if any(e.codigo == "unicidad" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 409
        if any(e.codigo == "no_encontrado" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 404
        # Sector inexistente o inactivo -> 400
        return jsonify({"status": "error", "message": errores[0].mensaje}), 400

    logger.info(
        "Actualizar cupo API actor_id=%s actor_email=%s cupo_id=%d",
        actor_id, actor_email, cupo_id
    )

    return jsonify({"data": _serializar_cupo(cupo_actualizado)}), 200


@api_bp.route('/quotas/<int:cupo_id>', methods=['DELETE'])
@token_requerido
@api_permission_required('cupos', 'eliminar')
def eliminar_quota(cupo_id):
    """Eliminar un cupo por ID."""
    logger = logging.getLogger(__name__)
    actor_id = request.usuario_actual.get("user_id")
    actor_email = request.usuario_actual.get("email")

    from src.core.Repository.cupo_repository import obtener_cupo_por_id

    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return jsonify({"status": "error", "message": "Cupo no encontrado"}), 404

    ok, errores = service_eliminar_cupo(cupo_id)

    if not ok:
        if any(e.codigo == "no_encontrado" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 404
        return jsonify({"status": "error", "message": errores[0].mensaje}), 400

    logger.info(
        "Eliminar cupo API actor_id=%s actor_email=%s cupo_id=%d",
        actor_id, actor_email, cupo_id
    )

    return jsonify({"status": "success", "message": "Cupo eliminado correctamente"}), 200

# endregion - QUOTAS (CUPOS) ENDPOINTS

#region - ENTREGAS ENDPOINTS
# ==========================================
# 1. GET /api/deliveries — Listar entregas
# ==========================================
@api_bp.route('/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def api_listar_entregas():
    """Lista las entregas registradas aplicando paginación y filtros opcionales."""

    filtros = request.args.to_dict()

    try:
        entregas, total, page, total_paginas = listar_entregas_service(filtros)
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400

    resultado = []
    for e in entregas:
        resultado.append({
            "id": e.id,
            "entregado_en": e.entregado_en.isoformat() if e.entregado_en else None,
            "entregado_por": e.entregado_por,
            "responsable_id": e.responsable_id,
            "detalles_pedido_ids": [d.detalle_pedido_id for d in e.detalles_entrega] if hasattr(e, 'detalles_entrega') else []
        })

    per_page = obtener_items_por_pagina()
    return jsonify({
        "status": "success",
        "data": resultado,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_paginas
        }
    }), 200



# ==========================================
# 2. POST /api/deliveries — Registrar entrega
# ==========================================
@api_bp.route('/deliveries', methods=['POST'])
@token_requerido
@api_permission_required('entregas', 'crear')
def api_registrar_entrega():
    """Registra una entrega múltiple para una o varias personas en simultáneo."""
    datos = request.get_json() or {}
    
    usuario_actual_id = request.usuario_actual.get("user_id")

    try:
        entrega_guardada = registrar_entrega_multiple(datos, usuario_actual_id)
        
        return jsonify({
            "status": "success",
            "message": "Entrega registrada de forma exitosa.",
            "entrega": {
                "id": entrega_guardada.id,
                "responsable_id": entrega_guardada.responsable_id,
                "entregado_por": entrega_guardada.entregado_por,
                "person_ids": datos.get('person_ids', []),
                "tipo_comida": datos.get('tipo_comida')
            }
        }), 201

    except ValueError as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 400
        
    except KeyError as e:

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 409


# ==========================================
# 3. GET /api/deliveries/{delivery_id} — Detalle
# ==========================================
@api_bp.route('/deliveries/<int:delivery_id>', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def api_obtener_detalle_entrega(delivery_id):
    """Obtiene los datos completos de una entrega específica por su ID."""
    entrega = obtener_detalle_entrega(delivery_id)
    
    if entrega is None:
        return jsonify({
            "status": "error",
            "message": f"La entrega con ID {delivery_id} no existe."
        }), 404
        
    return jsonify({
        "status": "success",
        "entrega": {
            "id": entrega.id,
            "entregado_en": entrega.entregado_en.isoformat() if entrega.entregado_en else None,
            "entregado_por": entrega.entregado_por,
            "responsable_id": entrega.responsable_id
        }
    }), 200


# ==========================================
# 4. GET /api/deliveries/summary — Resumen
# ==========================================
@api_bp.route('/deliveries/summary', methods=['GET'])
@token_requerido
@api_permission_required('resumenes', 'ver')
def api_obtener_resumen_entregas():
    """Devuelve el reporte agregado de totales autorizados vs entregados."""
    filtros = request.args.to_dict()

    if not filtros.get('fecha'):
        filtros['fecha'] = str(date.today())
    
    resumen = obtener_resumen_service(filtros)
    
    return jsonify({
        "status": "success",
        "data": resumen
    }), 200

#endregion - ENTREGAS ENDPOINTS

# region - CONFIGURATION ENDPOINT

@api_bp.route('/configuration', methods=['GET'])
@token_requerido
def get_configuration():
    """Devuelve los parámetros generales del sistema."""
    ajustes = obtener_ajustes()
    if ajustes is None:
        return jsonify({
            "items_por_pagina": 25,
            "sitio_deshabilitado": False,
            "mensaje_mantenimiento": "El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde."
        }), 200

    return jsonify({
        "items_por_pagina": ajustes.items_por_pagina,
        "sitio_deshabilitado": ajustes.sitio_deshabilitado,
        "mensaje_mantenimiento": ajustes.mensaje_mantenimiento
    }), 200
# endregion -
# region - Swagger Spec


@api_bp.route('/swagger.json')
def swagger_spec():
    """Devuelve la especificación OpenAPI que consume Swagger UI."""
    # Este mapa le dice a Swagger qué botones dibujar
    return jsonify({
        "openapi": "3.0.0",
        "info": {
            "title": "API Hospital - Gestión de Comidas",
            "version": "1.0.0",
            "description": "Documentación interactiva de los métodos de la API."
        },
        "servers": [
            {
                "url": "/",
                "description": "Servidor actual (Local o Producción)"
            }
        ],
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT"
                }
            }
        },
        "security": [
            {"BearerAuth": []}
        ],
        "tags": [
            {
                "name": "Autenticación",
                "description": "Login, logout y datos del usuario autenticado"
            },
            {
                "name": "Sectores y datos generales",
                "description": "Sectores, tipos de menú, tipos de personal y configuración global"
            },
            {
                "name": "Personal",
                "description": "Gestión de personal (listado, detalle, creación, edición, eliminación y consulta por sector)"
            },
            {
                "name": "Pedidos (Jefe de Servicio)",
                "description": "Creación, listado, detalle, modificación y eliminación de pedidos de comidas"
            },
            {
                "name": "Autorizaciones (Servicio de Alimentación)",
                "description": "Listado, detalle, autorización y rechazo de pedidos por Servicio de Alimentación"
            },
            {
                "name": "Cupos",
                "description": "Gestión de cupos por sector y tipo de comida"
            },
            {
                "name": "Comidas autorizadas",
                "description": "Consulta de comidas autorizadas global y por persona"
            },
            {
                "name": "Entregas",
                "description": "Registro y consulta de entregas de comidas"
            },
            {
                "name": "Resúmenes",
                "description": "Reportes y resúmenes agregados"
            },
            {
                "name": "Usuarios y sistema",
                "description": "Gestión de usuarios, cambio de rol y estado de la API"
            }
        ],
        "paths": {
            "/api/v1/status": {
                "get": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Verificar estado de la API",
                    "responses": {"200": {"description": "API Activa"}}
                }
            },
            "/api/v1/usuarios": {
                "get": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Obtener la lista paginada de usuarios",
                    "parameters": [
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Número de página"}
                    ],
                    "responses": {
                        "200": {"description": "Listado paginado: items, page, per_page, total y total_pages"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "Sin permiso usuarios.ver"}
                    }
                },
                "post": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Crear un nuevo usuario en el sistema",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                   "properties": {
                                        "nombre": {"type": "string", "example": "Juan"},
                                        "apellido": {"type": "string", "example": "Pérez"},
                                        "email": {"type": "string", "example": "juan@example.com"},
                                        "contrasena": {"type": "string", "example": "Clave12345", "description": "Mínimo 8 caracteres"},
                                        "confirmar_contrasena": {"type": "string", "example": "Clave12345", "description": "Debe coincidir con contrasena"},
                                        "dni": {"type": "string", "example": "12345678"},
                                        "rol_id": {"type": "integer", "example": 1},
                                        "sector_id": {
                                            "type": "integer",
                                            "nullable": True,
                                            "example": None,
                                            "description": "Opcional. Solo se usa si el rol es Jefe de Servicio (debe ser un sector activo)"
                                        }
                                    },
                                    "required": ["nombre", "apellido", "email", "contrasena", "confirmar_contrasena", "dni", "rol_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Usuario creado exitosamente"},
                        "400": {"description": "Error de validación en los datos proporcionados"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "No tienes permisos para crear usuarios"}
                    }
                }
            },
            "/api/v1/usuarios/{user_id}": {
                "put": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Editar un usuario existente",
                    "description": "Permite modificar los datos de un usuario. Para el rol Jefe de Servicio, el sector_id puede enviarse como null o vacío.",
                    "parameters": [
                        {
                            "name": "user_id",
                            "in": "path",
                            "required": True,
                            "description": "ID numérico del usuario a editar",
                            "schema": {"type": "integer"}
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "nombre": {"type": "string", "example": "Juan Modificado"},
                                        "apellido": {"type": "string", "example": "Pérez"},
                                        "email": {"type": "string", "example": "juan@example.com"},
                                        "dni": {"type": "string", "example": "12345678"},
                                        "rol_id": {"type": "integer", "example": 3},
                                        "sector_id": {
                                            "type": "integer", 
                                            "nullable": True,
                                            "example": None,
                                            "description": "ID del sector, o null si es Jefe de Servicio sin asignación"
                                        },
                                        "contrasena": {"type": "string", "example": "nueva123456", "description": "Opcional: si se omite se conserva la actual"},
                                        "confirmar_contrasena": {"type": "string", "example": "nueva123456", "description": "Obligatoria si se envía contrasena; debe coincidir"}
                                    },
                                    "required": ["nombre", "apellido", "email", "dni", "rol_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Usuario actualizado exitosamente"},
                        "400": {"description": "Error de validación en los datos proporcionados"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "No tienes permisos de administrador"},
                        "404": {"description": "Usuario no encontrado"}
                    }
                }
            },
            "/api/v1/auth/login": {
                "post": {
                    "tags": ["Autenticación"],
                    "summary": "Iniciar sesión de un usuario y obtener un token JWT",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string", "example": "usuario@example.com"},
                                        "password": {"type": "string", "example": "123456"}
                                    },
                                    "required": ["email", "password"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Autenticación exitosa"},
                        "401": {"description": "Usuario o contraseña incorrectos | Usuario inactivo"}
                    }
                }
            },
            "/api/v1/auth/logout": {
                "post": {
                    "tags": ["Autenticación"],
                    "summary": "Cerrar sesión de un usuario",
                    "responses": {"200": {"description": "Cierre de sesión exitoso"}}
                }
            },

            "/api/v1/requests": {
                "get": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Listar los pedidos del sector del usuario (Jefe de Servicio)",
                    "description": "El sector se toma del usuario autenticado. Devuelve los pedidos paginados con sus totales por comida y tipo de menú. Si se filtra por comida o menú, los totales respetan el filtro.",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha mínima (AAAA-MM-DD)"},
                        {"name": "fecha_hasta", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha máxima (AAAA-MM-DD)"},
                        {"name": "tipo_comida", "in": "query", "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}, "description": "Filtrar por tipo de comida"},
                        {"name": "tipo_menu_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por tipo de menú"},
                        {"name": "estado", "in": "query", "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]}, "description": "Filtrar por estado del pedido"},
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Número de página"}
                    ],
                    "responses": {
                        "200": {"description": "Listado paginado de pedidos con sus totales"},
                        "400": {"description": "Filtro inválido (fecha, tipo de comida o estado) o usuario sin sector"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.ver"}
                    }
                },
                "post": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Crear pedidos de comidas con periodicidad (Jefe de Servicio)",
                    "description": "El sector se toma del usuario autenticado. Se crea un pedido por cada día que cubre la carga: diaria = 1 día; semanal = 7 días desde la fecha de inicio; mensual = hasta el día anterior al mismo día del mes siguiente. Los días en que el sector ya tenía un pedido se omiten y se informan en 'omitidos'. Las personas que exceden el cupo quedan como Excepción. No admite fechas pasadas.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "periodicidad": {
                                            "type": "string",
                                            "enum": ["diaria", "semanal", "mensual"],
                                            "default": "diaria",
                                            "description": "Si se omite se asume diaria"
                                        },
                                        "fecha": {
                                            "type": "string",
                                            "format": "date",
                                            "description": "Día de inicio de la carga (AAAA-MM-DD)",
                                            "example": "2026-10-20"
                                        },
                                        "fecha_hasta": {
                                            "type": "string",
                                            "format": "date",
                                            "description": "Opcional. Si se envía debe coincidir con el fin calculado según la periodicidad",
                                            "example": "2026-10-20"
                                        },
                                        "comidas": {
                                            "type": "object",
                                            "description": "Ids de personas por tipo de comida",
                                            "additionalProperties": {
                                                "type": "array",
                                                "items": {"type": "integer"}
                                            },
                                            "example": {"almuerzo": [1, 3], "cena": [1]}
                                        }
                                    },
                                    "required": ["fecha", "comidas"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Pedidos creados. Devuelve 'creados' (id, fecha, estado y total_detalles de cada uno) y 'omitidos' (fechas que ya tenían pedido)"},
                        "400": {"description": "Datos inválidos: periodicidad, fecha (formato o pasada), fecha_hasta que no coincide, falta el detalle, persona inactiva o de otro sector"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "El usuario no tiene permiso pedidos.crear"},
                        "409": {"description": "El sector ya tiene pedido en todas las fechas indicadas (devuelve 'omitidos')"}
                    }
                }
            },
            "/api/v1/auth/me": {
                "get": {
                    "tags": ["Autenticación"],
                    "summary": "Consultar los datos del usuario autenticado actualmente",
                    "description": "Retorna el perfil completo del usuario dueño del token JWT vigente.",
                    "responses": {
                        "200": {
                            "description": "Datos del perfil obtenidos correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer", "example": 5},
                                            "nombre": {"type": "string", "example": "Carlos"},
                                            "apellido": {"type": "string", "example": "Gómez"},
                                            "email": {"type": "string", "example": "jefe.medicina@hospital.com"},
                                            "rol": {"type": "string", "example": "Jefe de Servicio"},
                                            "sector": {
                                                "type": "object",
                                                "nullable": True,
                                                "properties": {
                                                    "id": {"type": "integer", "example": 2},
                                                    "nombre": {"type": "string", "example": "Sector 1"}
                                                },
                                                "example": None
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "Token ausente, inválido, expirado o usuario inhabilitado"}
                    }
                }
            },
            "/api/v1/requests/{request_id}": {
                "get": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Obtener el detalle de un pedido (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del pedido"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "No es Jefe de Servicio o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"}
                    }
                },
                "put": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Modificar un pedido pendiente (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "fecha": {"type": "string", "format": "date", "example": "2026-10-10"},
                                        "comidas": {
                                            "type": "object",
                                            "additionalProperties": {"type": "array", "items": {"type": "integer"}},
                                            "example": {"almuerzo": [1, 3], "cena": [1]}
                                        }
                                    },
                                    "required": ["comidas"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Pedido modificado"},
                        "400": {"description": "Datos inválidos"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "No es Jefe de Servicio o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido ya fue autorizado o rechazado"}
                    }
                },
                "delete": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Eliminar un pedido pendiente (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "204": {"description": "Pedido eliminado"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido ya fue autorizado o rechazado"}
                    }
                }
            },
            "/api/v1/authorizations": {
                "get": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Listar pedidos de todos los sectores para autorización (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Devuelve pedidos paginados con totales pedidos y autorizados por separado. Los pedidos en estado confirmado son los pendientes.",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha mínima (AAAA-MM-DD)"},
                        {"name": "fecha_hasta", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha máxima (AAAA-MM-DD)"},
                        {"name": "sector_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por sector (opcional)"},
                        {"name": "tipo_comida", "in": "query", "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}, "description": "Filtrar por tipo de comida"},
                        {"name": "tipo_menu_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por tipo de menú"},
                        {"name": "estado", "in": "query", "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]}, "description": "Filtrar por estado del pedido"},
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Número de página"}
                    ],
                    "responses": {
                        "200": {"description": "Listado paginado de pedidos con totales pedidos y autorizados"},
                        "400": {"description": "Filtro inválido (fecha, tipo de comida o estado)"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"}
                    }
                }
            },
            "/api/v1/authorizations/{auth_id}": {
                "get": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Detalle completo de un pedido para autorización (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Devuelve detalle discriminado por comida y tipo de menú, con personas, condición, autorizado, y totales pedidos/autorizados por separado.",
                    "parameters": [
                        {"name": "auth_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del pedido para autorización"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"},
                        "404": {"description": "El pedido no existe"}
                    }
                },
                "put": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Autoriza un pedido completo (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Body: {\"solicitudes\": [{\"id\": <detalle_id>, \"autorizado\": true|false}, ...]}. La lista debe cubrir TODAS las solicitudes del pedido. Transacción todo-o-nada: marca cada detalle y pasa el pedido a estado autorizado con revisado_por y revisado_en.",
                    "parameters": [
                        {"name": "auth_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "solicitudes": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer", "example": 1},
                                                    "autorizado": {"type": "boolean", "example": True}
                                                },
                                                "required": ["id", "autorizado"]
                                            },
                                            "minItems": 1
                                        }
                                    },
                                    "required": ["solicitudes"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Pedido autorizado con totales resultantes"},
                        "400": {"description": "Body inválido, solicitudes faltantes o ids ajenos al pedido"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido no está en estado confirmado (ya autorizado/rechazado) o conflicto de concurrencia"}
                    }
                }
            },
            "/api/v1/authorizations/{auth_id}/reject": {
                "post": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Rechaza un pedido completo (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Body opcional: {\"motivo_rechazo\": \"texto\"}. Pasa el estado a rechazado con revisado_por, revisado_en y motivo_rechazo. Los detalles no se tocan. Un pedido rechazado no queda disponible para entrega pero sí visible en historial.",
                    "parameters": [
                        {"name": "auth_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "requestBody": {
                        "required": False,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "motivo_rechazo": {"type": "string", "example": "Cupo excedido sin justificación"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Pedido rechazado"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido no está en estado confirmado (ya autorizado/rechazado)"}
                    }
                }
            },
            "/api/v1/quotas": {
                "get": {
                    "tags": ["Cupos"],
                    "summary": "Listar cupos con filtros y paginación",
                    "description": "Filtros: sector_id, tipo_comida, page, sort (sector|fecha), order (asc|desc). Jefe de Servicio ve solo su sector.",
                    "parameters": [
                        {"name": "sector_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por sector"},
                        {"name": "tipo_comida", "in": "query", "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}, "description": "Filtrar por tipo de comida"},
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Página"},
                        {"name": "sort", "in": "query", "schema": {"type": "string", "enum": ["sector", "fecha"], "default": "sector"}, "description": "Campo de ordenamiento"},
                        {"name": "order", "in": "query", "schema": {"type": "string", "enum": ["asc", "desc"], "default": "asc"}, "description": "Sentido"}
                    ],
                    "responses": {
                        "200": {"description": "Lista de cupos con paginación"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.ver"}
                    }
                },
                "post": {
                    "tags": ["Cupos"],
                    "summary": "Crear un nuevo cupo",
                    "description": "Requiere permiso cupos.crear (Administrador, Servicio de Alimentación). Valida sector activo, tipo_comida válido, cantidad > 0, unicidad sector+tipo.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "sector_id": {"type": "integer", "example": 1},
                                        "tipo_comida": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"], "example": "almuerzo"},
                                        "cantidad": {"type": "integer", "example": 50, "minimum": 1}
                                    },
                                    "required": ["sector_id", "tipo_comida", "cantidad"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Cupo creado"},
                        "400": {"description": "Datos inválidos (campo faltante, tipo_comida inválido, cantidad <= 0, sector inexistente/inactivo)"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.crear"},
                        "404": {"description": "Sector no existe"},
                        "409": {"description": "Ya existe cupo para ese sector y tipo de comida"}
                    }
                }
            },
            "/api/v1/quotas/{id}": {
                "get": {
                    "tags": ["Cupos"],
                    "summary": "Obtener un cupo por ID",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del cupo"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.ver o Jefe de Servicio accede a sector ajeno"},
                        "404": {"description": "Cupo no encontrado"}
                    }
                },
                "put": {
                    "tags": ["Cupos"],
                    "summary": "Actualizar un cupo",
                    "description": "Requiere permiso cupos.editar (Administrador, Servicio de Alimentación). Jefe de Servicio no puede editar.",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "sector_id": {"type": "integer", "example": 1},
                                        "tipo_comida": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"], "example": "almuerzo"},
                                        "cantidad": {"type": "integer", "example": 50, "minimum": 1}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Cupo actualizado"},
                        "400": {"description": "Datos inválidos"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.editar o Jefe de Servicio"},
                        "404": {"description": "Cupo o sector no encontrado"},
                        "409": {"description": "Unicidad violada (sector+tipo_comida ya existe)"}
                    }
                },
                "delete": {
                    "tags": ["Cupos"],
                    "summary": "Eliminar un cupo",
                    "description": "Requiere permiso cupos.eliminar (Administrador, Servicio de Alimentación). Jefe de Servicio y Sector Comedor no pueden eliminar.",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "responses": {
                        "200": {"description": "Cupo eliminado"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.eliminar"},
                        "404": {"description": "Cupo no encontrado"}
                    }
                }
            },
            "/api/v1/personal": {
                "get": {
                    "tags": ["Personal"],
                    "summary": "Obtener una lista del personal filtrado según los parámetros enviados",
                    "parameters": [
                        {
                            "name": "sector",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a filtrar (ignorado si el usuario es Jefe de Servicio)"
                        },
                        {
                            "name": "tipo_personal",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del tipo de personal a filtrar"
                        },
                        {
                            "name": "dni",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "DNI del personal (solo números)"
                        },
                        {
                            "name": "nombre",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Búsqueda por nombre o apellido"
                        },
                        {
                            "name": "activo",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "boolean", "default": True},
                            "description": "Filtrar por estado activo/inactivo (por defecto True)"
                        },
                        {
                            "name": "page",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "default": 1},
                            "description": "Número de página (por defecto 1)"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista del personal obtenida correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer", "example": 12},
                                                "dni": {"type": "string", "example": "38123456"},
                                                "nombre": {"type": "string", "example": "Juan"},
                                                "apellido": {"type": "string", "example": "Pérez"},
                                                "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                                "sector": {"type": "string", "example": "Guardia"},
                                                "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                                "activo": {"type": "boolean", "example": True}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Parámetros inválidos o filtros no permitidos",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Filtros no permitidos o inválidos: parametro_invalido"}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (falta de permisos)"}
                    }
                },
                "post": {
                                    "tags": ["Personal"],
                                    "summary": "Crear un nuevo miembro del personal",
                                    "requestBody": {
                                        "required": True,
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "type": "object",
                                                    "properties": {
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "tipo_personal_id": {"type": "integer", "example": 1},
                                                        "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                        "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2}
                                                    },
                                                    "required": ["dni", "nombre", "apellido", "tipo_personal_id"]
                                                }
                                            }
                                        }
                                    },
                                    "responses": {
                                        "201": {
                                            "description": "Personal creado exitosamente",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "id": {"type": "integer", "example": 15},
                                                            "dni": {"type": "string", "example": "38123456"},
                                                            "nombre": {"type": "string", "example": "Juan"},
                                                            "apellido": {"type": "string", "example": "Pérez"},
                                                            "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                            "tipo_personal_id": {"type": "integer", "example": 1},
                                                            "tipo_personal": {"type": "string", "example": "Médico"},
                                                            "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                            "sector": {"type": "string", "example": "Guardia"},
                                                            "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                            "tipo_menu": {"type": "string", "example": "General"},
                                                            "activo": {"type": "boolean", "example": True}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "400": {
                                            "description": "Error de validación en los datos ingresados",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Error de validación"},
                                                            "detalles": {"type": "object"}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                                        "403": {
                                            "description": "Permisos insuficientes (p. ej. Jefe de Servicio creando un Residente o intentando crear en otro sector)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Permisos insuficientes"},
                                                            "mensaje": {"type": "string", "example": "Solo puede registrar personal en su propio sector (Sector ID: 3)."}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "409": {
                                            "description": "Conflicto de datos (DNI ya registrado)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Conflicto de datos"},
                                                            "detalles": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "dni": {"type": "string", "example": "El DNI ya se encuentra registrado."}
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                },
            },
            "/api/v1/personal/{person_id}": {
                "get": {
                    "tags": ["Personal"],
                    "summary": "Obtener el detalle de una persona por su ID",
                    "parameters": [
                        {
                            "name": "person_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del miembro del personal a consultar"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Detalles de la persona obtenidos correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer", "example": 12},
                                            "dni": {"type": "string", "example": "38123456"},
                                            "nombre": {"type": "string", "example": "Juan"},
                                            "apellido": {"type": "string", "example": "Pérez"},
                                            "tipo_personal_id": {"type": "integer", "nullable": True, "example": 1},
                                            "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                            "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                            "sector": {"type": "string", "example": "Guardia"},
                                            "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                            "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                            "activo": {"type": "boolean", "example": True}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {
                            "description": "Acceso prohibido (sin permisos generales o intentando acceder a una persona de otro sector sin ser Residente)",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {
                                                "type": "string",
                                                "example": "No tiene permisos para acceder a la información de personal de otro sector."
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Persona no encontrada",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Persona no encontrada"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "put": {
                                    "tags": ["Personal"],
                                    "summary": "Actualizar los datos de un miembro del personal",
                                    "parameters": [
                                        {
                                            "name": "person_id",
                                            "in": "path",
                                            "required": True,
                                            "schema": {"type": "integer"},
                                            "description": "ID del miembro del personal a modificar"
                                        }
                                    ],
                                    "requestBody": {
                                        "required": False,
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "type": "object",
                                                    "properties": {
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "tipo_personal_id": {"type": "integer", "example": 1},
                                                        "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                        "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                        "activo": {"type": "boolean", "example": True}
                                                    }
                                                }
                                            }
                                        }
                                    },
                                    "responses": {
                                        "200": {
                                            "description": "Personal actualizado exitosamente",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "id": {"type": "integer", "example": 12},
                                                            "dni": {"type": "string", "example": "38123456"},
                                                            "nombre": {"type": "string", "example": "Juan"},
                                                            "apellido": {"type": "string", "example": "Pérez"},
                                                            "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                            "tipo_personal_id": {"type": "integer", "example": 1},
                                                            "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                                            "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                            "sector": {"type": "string", "example": "Guardia"},
                                                            "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                            "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                                            "activo": {"type": "boolean", "example": True}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "400": {
                                            "description": "Datos de entrada inválidos",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Datos de entrada inválidos"},
                                                            "detalles": {"type": "object"}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                                        "403": {
                                            "description": "Permisos insuficientes (p. ej. Jefe de Servicio intentando modificar un Residente, alguien de otro sector, o cambiar a tipo Residente)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Permisos insuficientes"},
                                                            "mensaje": {"type": "string", "example": "Un Jefe de Servicio no puede modificar personas de tipo Residente."}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "404": {
                                            "description": "Persona no encontrada",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Persona no encontrada"}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "409": {
                                            "description": "Conflicto de datos (DNI ya registrado en otra persona)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Conflicto de datos"},
                                                            "detalles": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "DNI": {"type": "string", "example": "El DNI ingresado ya pertenece a otra persona."}
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                },
                         "delete": {
                                            "tags": ["Personal"],
                                            "summary": "Eliminar o desactivar físicamente/lógicamente un miembro del personal",
                                            "parameters": [
                                                {
                                                    "name": "person_id",
                                                    "in": "path",
                                                    "required": True,
                                                    "schema": {"type": "integer"},
                                                    "description": "ID del miembro del personal a eliminar o desactivar"
                                                }
                                            ],
                                            "responses": {
                                                "200": {
                                                    "description": "Personal eliminado o desactivado correctamente",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "mensaje": {
                                                                        "type": "string",
                                                                        "example": "El personal fue desactivado correctamente."
                                                                    },
                                                                    "accion": {
                                                                        "type": "string",
                                                                        "example": "desactivado"
                                                                    }
                                                                }
                                                            }
                                                        }
                                                    }
                                                },
                                                "401": {"description": "No autorizado (token no enviado o inválido)"},
                                                "403": {
                                                    "description": "Permisos insuficientes (p. ej. Jefe de Servicio intentando eliminar un Residente o personal de otro sector)",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "error": {"type": "string", "example": "Permisos insuficientes"},
                                                                    "mensaje": {
                                                                        "type": "string",
                                                                        "example": "Un Jefe de Servicio no puede eliminar personas de tipo Residente."
                                                                    }
                                                                }
                                                            }
                                                        }
                                                    }
                                                },
                                                "404": {
                                                    "description": "Recurso no encontrado",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "error": {"type": "string", "example": "Recurso no encontrado"},
                                                                    "mensaje": {"type": "string", "example": "La persona solicitada no existe."}
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        },
            },

            "/api/v1/sectors": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Listar sectores",
                    "parameters": [
                        {
                            "name": "estado",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "enum": ["activo", "todos"], "default": "activo"},
                            "description": "Filtra por estado. Por defecto solo sectores activos."
                        },
                        {
                            "name": "page",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "minimum": 1, "default": 1},
                            "description": "Número de página. El tamaño de página sale de los ajustes del sistema (máximo 25)."
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista de sectores",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 1},
                                                        "nombre": {"type": "string", "example": "Guardia"},
                                                        "descripcion": {"type": "string", "example": "Sector de guardia"},
                                                        "estado": {"type": "string", "enum": ["activo", "inactivo"], "example": "activo"}
                                                    }
                                                }
                                            },
                                            "pagination": {
                                                "type": "object",
                                                "properties": {
                                                    "page": {"type": "integer", "example": 1},
                                                    "per_page": {"type": "integer", "example": 25},
                                                    "total": {"type": "integer", "example": 42},
                                                    "total_pages": {"type": "integer", "example": 2}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {"description": "Parámetro 'estado' inválido"},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (por ejemplo, Jefe de Servicio)"}
                    }
                }
            },
            "/api/v1/sectors/{sector_id}": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener un sector por ID (incluye inactivos)",
                    "parameters": [
                        {
                            "name": "sector_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del sector"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Sector encontrado",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer", "example": 1},
                                                    "nombre": {"type": "string", "example": "Guardia"},
                                                    "descripcion": {"type": "string", "example": "Sector de guardia"},
                                                    "estado": {"type": "string", "enum": ["activo", "inactivo"], "example": "activo"}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso"},
                        "404": {"description": "El sector no existe"}
                    }
                }
            },

            "/api/v1/sectores/{sector_id}/personal": {
                "get": {
                    "tags": ["Personal"],
                    "summary": "Listar el personal activo perteneciente a un sector específico",
                    "parameters": [
                        {
                            "name": "sector_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a consultar"
                        },
                        {
                            "name": "fecha",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Fecha de consulta en formato YYYY-MM-DD (por defecto la fecha actual)"
                        },
                        {
                            "name": "pagina",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "default": 1},
                            "description": "Número de página para la paginación"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista paginada de personal del sector obtenida exitosamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "sector_id": {"type": "integer", "example": 3},
                                            "sector_nombre": {"type": "string", "example": "Guardia"},
                                            "fecha": {"type": "string", "format": "date", "example": "2026-10-11"},
                                            "pagina_actual": {"type": "integer", "example": 1},
                                            "por_pagina": {"type": "integer", "example": 10},
                                            "total": {"type": "integer", "example": 25},
                                            "personal": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 12},
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                        "tipo_personal_id": {"type": "integer", "nullable": True, "example": 1},
                                                        "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                                        "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                        "sector": {"type": "string", "nullable": True, "example": "Guardia"},
                                                        "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                        "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                                        "activo": {"type": "boolean", "example": True}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Error de validación en la fecha ingresada",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Error de validación"},
                                            "mensaje": {"type": "string", "example": "El formato de la fecha debe ser YYYY-MM-DD."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {
                            "description": "Permisos insuficientes (rol no permitido o Jefe de Servicio intentando listar otro sector)",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Permisos insuficientes"},
                                            "mensaje": {"type": "string", "example": "Un Jefe de Servicio solo puede listar el personal perteneciente a su propio sector."}
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Sector no encontrado",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Recurso no encontrado"},
                                            "mensaje": {"type": "string", "example": "El sector con ID 3 no existe."}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/v1/authorized-meals": {
                "get": {
                    "tags": ["Comidas autorizadas"],
                    "summary": "Consultar las comidas autorizadas filtradas por distintos criterios",
                    "parameters": [
                        {
                            "name": "fecha",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Fecha a consultar en formato YYYY-MM-DD"
                        },
                        {
                            "name": "dni",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "DNI de la persona"
                        },
                        {
                            "name": "nombre",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Nombre o apellido de la persona"
                        },
                        {
                            "name": "sector",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a filtrar"
                        },
                        {
                            "name": "tipo_comida",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Tipo de comida (p. ej. Almuerzo, Cena)"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista de comidas autorizadas obtenida con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "detalle_id": {"type": "integer", "example": 101},
                                                "pedido_id": {"type": "integer", "example": 45},
                                                "fecha": {"type": "string", "format": "date", "example": "2026-10-11"},
                                                "persona": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 12},
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                        "sector": {"type": "string", "example": "Guardia"}
                                                    }
                                                },
                                                "comida": {
                                                    "type": "object",
                                                    "properties": {
                                                        "tipo_comida": {"type": "string", "example": "Almuerzo"},
                                                        "tipo_menu": {"type": "string", "example": "General"},
                                                        "condicion": {"type": "string", "example": "Regular"}
                                                    }
                                                },
                                                "entregado": {"type": "boolean", "example": False}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Error en los parámetros enviados",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Formato de fecha inválido."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (falta de permisos)"}
                    }
                }
            },
            "/api/v1/authorized-meals/{person_id}": {
                "get": {
                    "tags": ["Comidas autorizadas"],
                    "summary": "Consultar las comidas autorizadas para una persona específica en una fecha determinada",
                    "parameters": [
                        {
                            "name": "person_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del miembro del personal a consultar"
                        },
                        {
                            "name": "fecha",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Fecha a consultar en formato YYYY-MM-DD (por defecto la fecha actual)"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Comidas autorizadas de la persona obtenidas con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "fecha": {"type": "string", "format": "date", "example": "2026-10-11"},
                                            "persona": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer", "example": 12},
                                                    "dni": {"type": "string", "example": "38123456"},
                                                    "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                    "sector": {"type": "string", "example": "Guardia"}
                                                }
                                            },
                                            "comidas_autorizadas": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "detalle_id": {"type": "integer", "example": 101},
                                                        "pedido_id": {"type": "integer", "example": 45},
                                                        "tipo_comida": {"type": "string", "example": "Almuerzo"},
                                                        "tipo_menu": {"type": "string", "example": "General"},
                                                        "condicion": {"type": "string", "example": "Regular"},
                                                        "entregado": {"type": "boolean", "example": False}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Error en el formato de la fecha u otros parámetros",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Formato de fecha inválido."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (falta de permisos)"},
                        "404": {
                            "description": "Persona no encontrada",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Persona con ID 12 no encontrada"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/v1/menu-types": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener el listado de todos los tipos de menú disponibles",
                    "responses": {
                        "200": {
                            "description": "Lista de tipos de menú obtenida con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer", "example": 1},
                                                "nombre": {"type": "string", "example": "General"}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"}
                    }
                }
            },
            "/api/v1/configuration": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Consultar los parámetros generales del sistema",
                    "responses": {
                        "200": {
                            "description": "Parámetros generales obtenidos con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "items_por_pagina": {"type": "integer", "example": 10},
                                            "sitio_deshabilitado": {"type": "boolean", "example": False},
                                            "mensaje_mantenimiento": {"type": "string", "example": "El sitio se encuentra en mantenimiento."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"}
                    }
                }
            },
            "/api/v1/personal-types": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener el listado de todos los tipos de personal disponibles",
                    "responses": {
                        "200": {
                            "description": "Lista de tipos de personal obtenida con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer", "example": 1},
                                                "nombre": {"type": "string", "example": "Médico"}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"}
                    }
                }
            },
            "/api/v1/summaries/requests": {
                "get": {
                    "tags": ["Resúmenes"],
                    "summary": "Resumen de comidas pedidas (Servicio de Alimentación; Jefe de Servicio limitado a su sector)",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "fecha_hasta", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "sector_id", "in": "query", "required": False, "schema": {"type": "integer"},
                         "description": "Ignorado si quien consulta es Jefe de Servicio: se usa su propio sector."},
                        {"name": "tipo_comida", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "tipo_menu_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "agrupar_por", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas: dia | semana | mes (solo uno), sector, comida, tipo_menu. Ej: semana,comida"}
                    ],
                    "responses": {
                        "200": {"description": "Totales de comidas pedidas (total, regulares y excepciones), agrupados según agrupar_por"},
                        "400": {"description": "Filtros inválidos, o Jefe de Servicio sin sector asignado"},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (por ejemplo, Sector Comedor)"}
                    }
                }
            },
            "/api/v1/summaries/authorizations": {
                "get": {
                    "tags": ["Resúmenes"],
                    "summary": "Resumen de comidas pedidas vs. autorizadas, con la diferencia (Servicio de Alimentación)",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "fecha_hasta", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "sector_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "tipo_comida", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "tipo_menu_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "agrupar_por", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas: dia | semana | mes (solo uno), sector, comida, tipo_menu. Ej: semana,comida"}
                    ],
                    "responses": {
                        "200": {"description": "Totales pedidas, autorizadas y diferencia, agrupados según agrupar_por"},
                        "400": {"description": "Filtros inválidos"},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (solo Servicio de Alimentación)"}
                    }
                }
            },
            "/api/v1/summaries/deliveries": {
                "get": {
                    "tags": ["Resúmenes"],
                    "summary": "Resumen de comidas autorizadas vs. entregadas, con la diferencia (Servicio de Alimentación)",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "fecha_hasta", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "sector_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "tipo_comida", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "tipo_menu_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "agrupar_por", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas: dia | semana | mes (solo uno), sector, comida, tipo_menu. Ej: semana,comida"}
                    ],
                    "responses": {
                        "200": {"description": "Totales autorizadas, entregadas y diferencia, agrupados según agrupar_por"},
                        "400": {"description": "Filtros inválidos"},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (solo Servicio de Alimentación)"}
                    }
                }
            },
            "/api/v1/deliveries": {
                "get": {
                    "tags": ["Entregas"],
                    "summary": "Listar entregas registradas",
                    "description": "Permite listar las entregas aplicando paginación y filtros opcionales por fecha y tipo de comida.",
                    "parameters": [
                        {"name": "Fecha", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}, "example": "2026-10-15"},
                        {"name": "Tipo_comida", "in": "query", "required": False, "schema": {"type": "string"}, "example": "Almuerzo"},
                        {"name": "page", "in": "query", "required": False, "schema": {"type": "integer", "default": 1}},
                        {"name": "per_page", "in": "query", "required": False, "schema": {"type": "integer", "default": 10}}
                    ],
                    "responses": {
                        "200": {"description": "Listado obtenido de forma exitosa"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "Sin permisos suficientes"}
                    }
                },
                "post": {
                    "tags": ["Entregas"],
                    "summary": "Registrar una nueva entrega múltiple",
                    "description": "Registra el retiro de raciones para una o varias personas a la vez. Fecha, hora y operador se completan automáticamente en el servidor.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "person_ids": {
                                            "type": "array",
                                            "items": {"type": "integer"},
                                            "example": [1, 2, 3]
                                        },
                                        "tipo_comida": {"type": "string", "example": "Almuerzo"},
                                        "responsable_id": {"type": "integer", "example": 1}
                                    },
                                    "required": ["person_ids", "tipo_comida", "responsable_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Entrega registrada exitosamente"},
                        "400": {"description": "Alguna persona no posee una autorización vigente para la comida u hoy"},
                        "401": {"description": "Token inválido o ausente"},
                        "409": {"description": "Conflicto: la comida de alguna de las personas indicadas ya fue entregada"}
                    }
                }
            },
            "/api/v1/deliveries/{delivery_id}": {
                "get": {
                    "tags": ["Entregas"],
                    "summary": "Obtener el detalle de una entrega",
                    "parameters": [
                        {
                            "name": "delivery_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "example": 1
                        }
                    ],
                    "responses": {
                        "200": {"description": "Detalle de la entrega devuelto con éxito"},
                        "401": {"description": "Token inválido"},
                        "404": {"description": "La entrega especificada no existe"}
                    }
                }
            },
            "/api/v1/deliveries/summary": {
                "get": {
                    "tags": ["Entregas"],
                    "summary": "Obtener el resumen de totales autorizados vs entregados",
                    "description": "Permite consultar el total acumulado de raciones autorizadas por alimentación frente a las raciones retiradas en comedor.",
                    "parameters": [
                        {"name": "fecha", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}, "example": "2026-10-15"},
                        {"name": "tipo_comida", "in": "query", "required": False, "schema": {"type": "string"}, "example": "Almuerzo"}
                    ],
                    "responses": {
                        "200": {"description": "Resumen consolidado generado exitosamente"},
                        "401": {"description": "Token inválido o ausente"},
                        "403": {"description": "Permisos insuficientes para acceder a reportes"}
                    }
                }
            },
        }
    })
# endregion - Swagger Spec
