
import math
from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.Repository.usuarios_repository import (
    listar_usuarios_busqueda,
    obtener_usuario_por_id,
)
from src.core.services.usuario_service import (editar_usuario as service_editar_usuario,
    crear_usuario as service_crear_usuario
)



usuarios_api_bp = Blueprint('autenticacion_api', __name__, url_prefix='/api/v1')

@usuarios_api_bp.route('/usuarios', methods=['GET'])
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


@usuarios_api_bp.route('/usuarios', methods=['POST'])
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


@usuarios_api_bp.route('/usuarios/<int:user_id>', methods=['PUT'])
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
