from flask import Blueprint, jsonify, request
from src.core.Repository.personal_repository import (
    listar_personal,
    obtener_personal_por_id,
    crear_personal,
    actualizar_personal,
    eliminar_o_desactivar_personal
)
from src.core.Repository.pedido_repository import obtener_comidas_autorizadas
from src.core.Repository.menu_repository import listar_tipos_menu
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from datetime import date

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

api_meals_bp = Blueprint('api_meals', __name__, url_prefix='/api')

@api_meals_bp.route('/authorized-meals', methods=['GET'])
def consultar_comidas_autorizadas_api():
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

@api_meals_bp.route('/authorized-meals/<int:person_id>', methods=['GET'])
def consultar_comidas_autorizadas_persona_api(person_id):
    # 1. Validar que la persona existe (Requisito: Errores 404)
    persona = obtener_personal_por_id(person_id)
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

@api_meals_bp.route('/menu-types', methods=['GET'])
def listar_tipos_menu_api():
    tipos_menu = listar_tipos_menu()

    resultado = [
        {
            "id": tm.id,
            "nombre": tm.nombre
        }
        for tm in tipos_menu
    ]

    return jsonify(resultado), 200

@api_meals_bp.route('/personnel-types', methods=['GET'])
def listar_tipos_personal_api():
    tipos = listar_tipos_personal()

    resultado = [
        {
            "id": tp.id,
            "nombre": tp.nombre
        }
        for tp in tipos
    ]

    return jsonify(resultado), 200

