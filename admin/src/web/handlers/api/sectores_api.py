import math

from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.sectores_service import (
    POR_PAGINA_MAX,
    listar_sectores,
    validar_estado_api,
)
from src.core.Repository.sectores_repository import obtener_sector_por_id


sectores_api_bp = Blueprint('sectores_api', __name__, url_prefix='/api/v1')


def _sector_a_dict(sector, completo=False):
    """Serializa un sector; con completo=True suma las fechas de alta y modificación."""
    datos = {
        "id": sector.id,
        "nombre": sector.nombre,
        "descripcion": sector.descripcion,
        "estado": "activo" if sector.activo else "inactivo"
    }
    if completo:
        datos["creado"] = sector.created_at.isoformat() if sector.created_at else None
        datos["modificado"] = sector.updated_at.isoformat() if sector.updated_at else None
    return datos


# 1. Listar sectores
@sectores_api_bp.route('/sectors', methods=['GET'])
@token_requerido
@api_permission_required('sectores', 'ver')
def listar_sectores_api():
    """
    Obtiene la lista paginada de sectores en formato JSON.

    Query Params:
        estado (str): 'activo' (default) o 'todos'.
        page (int): Número de página (default: 1).

    Respuestas:
        200 OK: Objeto JSON con los sectores y los datos de paginación.
        400 Bad Request: Si el parámetro 'estado' es inválido.
        403 Forbidden: Si el rol no tiene permiso (por ejemplo, Jefe de Servicio).
    """

    # 1. Validar el parámetro 'estado'
    estado, errores = validar_estado_api(request.args.get('estado'))
    if errores:
        return jsonify({
            "status": "error",
            "message": errores["estado"]
        }), 400

    # --- Paginación (el tamaño sale de Ajustes, con tope de 25 por el enunciado) ---
    pagina = max(request.args.get('page', 1, type=int) or 1, 1)

    por_pagina = min(obtener_items_por_pagina(), POR_PAGINA_MAX)

    # 2. Llamada al servicio/repositorio
    sectores, total = listar_sectores(estado, pagina, por_pagina)

    # 3. Formatear la respuesta JSON
    return jsonify({
        "data": [_sector_a_dict(s) for s in sectores],
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": math.ceil(total / por_pagina) if total else 1
        }
    }), 200


# 2. Detalle de un sector por ID
@sectores_api_bp.route('/sectors/<int:sector_id>', methods=['GET'])
@token_requerido
@api_permission_required('sectores', 'ver')
def obtener_sector_api(sector_id):
    """
    Obtiene los detalles de un sector por su ID (incluye sectores inactivos).

    Parámetros de URL:
        sector_id (int): Identificador único del sector.

    Respuestas:
        200 OK: Objeto JSON con los datos del sector.
        404 Not Found: Si no existe un sector con el ID especificado.
    """

    sector = obtener_sector_por_id(sector_id)
    if not sector:
        return jsonify({
            "status": "error",
            "message": f"No existe un sector con ID {sector_id}."
        }), 404

    return jsonify({"data": _sector_a_dict(sector, completo=True)}), 200
