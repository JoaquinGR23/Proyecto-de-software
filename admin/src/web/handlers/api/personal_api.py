import math
from flask import Blueprint, jsonify, request
from datetime import date, datetime
from .autenticacion_api import token_requerido, api_permission_required

from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.personal_service import (
    actualizar_personal,
    crear_personal,
    eliminar_o_desactivar_personal,
    listar_personal,
    listar_personal_por_sector,
    obtener_personal_por_id as obtener_por_id,
    resolver_sector_para_busqueda,
)


personal_api_bp = Blueprint('personal_api', __name__, url_prefix='/api/v1')

FILTROS_PERMITIDOS = {'dni', 'nombre', 'sector', 'tipo_personal', 'page', 'activo', 'order_by', 'order_dir'}
# 1. Listar personal 
@personal_api_bp.route('/personal', methods=['GET'])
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

@personal_api_bp.route('/personal/<int:person_id>', methods=['GET'])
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


@personal_api_bp.route('/personal', methods=['POST'])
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


@personal_api_bp.route('/personal/<int:person_id>', methods=['PUT'])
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


@personal_api_bp.route('/personal/<int:person_id>', methods=['DELETE'])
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

@personal_api_bp.route('/sectores/<int:sector_id>/personal', methods=['GET'])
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