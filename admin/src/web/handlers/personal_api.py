from flask import Blueprint, jsonify, request
from src.core.Repository.personal.personal_repository import (
    listar_personal,
    obtener_personal_por_id,
    crear_personal,
    actualizar_personal,
    eliminar_o_desactivar_personal
)

api_personal_bp = Blueprint('api_personal', __name__, url_prefix='/api/v1/personal')

# 1. Listar personal (con soporte opcional para filtros que envíes por Query Params)
@api_personal_bp.route('/', methods=['GET'])
def listar_personal_api():
    # Extraemos filtros si los mandan en la URL, o pasa dict vacío para traer todos
    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)
    sector_id = request.args.get('sector', type=int)
    tipo_personal_id = request.args.get('tipo_personal', type=int)

    lista, total, page, per_page = listar_personal(
        page=1,
        dni=dni,
        nombre_o_apellido=nombre,
        sector_id=sector_id,
        tipo_personal_id=tipo_personal_id
    )

    resultado = [
        {
            "id": p.id,
            "dni": p.dni,
            "nombre": p.nombre,
            "apellido": p.apellido,
            "nombre_completo": f"{p.nombre} {p.apellido}",
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "sector": p.sector.nombre if p.sector else "Residente",
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        }
        for p in lista
    ]
    return jsonify(resultado), 200

# 2. Detalle de una persona por ID
@api_personal_bp.route('/<int:person_id>', methods=['GET'])
def obtener_persona_api(person_id):
    persona = obtener_personal_por_id(person_id)
    if not persona:
        return jsonify({"error": "Persona no encontrada"}), 404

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
@api_personal_bp.route('/', methods=['POST'])
def crear_persona_api():
    data = request.get_json() or {}

    payload = {
        "dni": data.get("dni"),
        "firstname": data.get("nombre"),
        "lastname": data.get("apellido"),
        "staff_type_id": data.get("tipo_personal_id"),
        "menu_type_id": data.get("tipo_menu_id"),
        "sector_id": data.get("sector_id"),
    }

    exito, persona, errores = crear_personal(payload)

    if not exito:
        return jsonify({"error": "Error de validación", "detalles": errores}), 400

    # Construimos la respuesta con todos los datos de la entidad recién persistida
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
@api_personal_bp.route('/<int:person_id>', methods=['PUT'])
def editar_persona_api(person_id):
    persona = obtener_personal_por_id(person_id)
    if not persona:
        return jsonify({"error": "Persona no encontrada"}), 404

    data = request.get_json() or {}

    payload = {
        "dni": data.get("dni", persona.dni),
        "firstname": data.get("nombre", persona.nombre),
        "lastname": data.get("apellido", persona.apellido),
        "staff_type_id": data.get("tipo_personal_id", persona.tipo_personal_id),
        "menu_type_id": data.get("tipo_menu_id", persona.tipo_menu_id),
        "sector_id": data.get("sector_id", persona.sector_id),
        "is_active": data.get("activo", persona.activo),
    }

    exito, persona_act, errores = actualizar_personal(person_id, payload)

    if not exito:
        return jsonify({"error": "Error de validación", "detalles": errores}), 400

    return jsonify({"mensaje": "Personal actualizado correctamente"}), 200

# 5. Eliminar / Desactivar según reglas del dominio
@api_personal_bp.route('/<int:person_id>', methods=['DELETE'])
def eliminar_persona_api(person_id):
    exito, accion, mensaje = eliminar_o_desactivar_personal(person_id)

    if not exito:
        return jsonify({"error": mensaje}), 400

    return jsonify({"mensaje": mensaje, "accion": accion}), 200

@api_personal_bp.route('/sectores/<int:sector_id>/personal', methods=['GET'])
def listar_personal_por_sector_api(sector_id):
    # 1. Validar existencia del sector -> 404
    sector = obtener_sector_por_id(sector_id)
    if not sector:
        return jsonify({"error": "El sector no existe"}), 404

    # 2. Validar regla de negocio de Jefe de Servicio -> 403
    # if current_user.es_jefe_de_servicio() and current_user.sector_id != sector_id:
    #     return jsonify({"error": "No tiene permisos para ver personal de este sector"}), 403

    # 3. Obtener query params de paginación
    page = request.args.get('page', default=1, type=int)
    per_page = request.args.get('per_page', type=int)

    # 4. Reutilizamos directamente listar_personal exigiendo activo=True
    lista, total, page_actual, per_page_actual = listar_personal(
        page=page,
        per_page=per_page,
        sector_id=sector_id,
        activo=True
    )

    # 5. Formatear la respuesta JSON
    resultado = [
        {
            "id": p.id,
            "dni": p.dni,
            "nombre": p.nombre,
            "apellido": p.apellido,
            "nombre_completo": f"{p.nombre} {p.apellido}",
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        }
        for p in lista
    ]

    return jsonify(resultado), 200