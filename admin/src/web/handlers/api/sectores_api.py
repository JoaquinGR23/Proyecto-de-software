
from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.validaciones import calcular_total_paginas, leer_pagina
from src.core.services.sectores_service import (
    POR_PAGINA_MAX,
    listar_sectores,
    validar_estado_api,
)
from src.core.Repository.sectores_repository import obtener_sector_por_id


sectores_api_bp = Blueprint('sectores_api', __name__, url_prefix='/api/v1')

MAX_PER_PAGE = 100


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
        per_page (int, opcional): Cantidad de ítems por página, entre 1 y 100. Si no se envía, se usa el valor de Ajustes con tope 25.

    Respuestas:
        200 OK: Objeto JSON con los sectores y los datos de paginación.
        400 Bad Request: Si el parámetro 'estado' o 'per_page' es inválido.
        403 Forbidden: Si el rol no tiene permiso (por ejemplo, Jefe de Servicio).
    """

    # 1. Validar el parámetro 'estado'
    estado, errores = validar_estado_api(request.args.get('estado'))
    if errores:
        return api_error(400, errores.get("estado", "Parámetro estado inválido"))

    # --- Paginación ---
    pagina = leer_pagina(request.args.get('page'))

    # per_page opcional, validado entre 1 y MAX_PER_PAGE
    per_page_param = request.args.get('per_page')
    if per_page_param is not None:
        try:
            per_page_val = int(per_page_param)
            if per_page_val < 1 or per_page_val > MAX_PER_PAGE:
                raise ValueError
        except ValueError:
            errores_per_page = {'per_page': ['per_page debe ser un entero entre 1 y 100.']}
            return api_error(400, 'Parámetro per_page inválido', errors=errores_per_page)
        por_pagina = per_page_val
    else:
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
            "total_pages": calcular_total_paginas(total, por_pagina)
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
        return api_error(404, f"No existe un sector con ID {sector_id}.")

    return jsonify({"data": _sector_a_dict(sector, completo=True)}), 200
