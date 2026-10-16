from flask import Blueprint, jsonify, request, current_app

from .autenticacion_api import token_requerido, api_permission_required
from src.core.services.sectores_service import listar_sectores_paginado, validar_estado_api
from src.core.Repository.sectores_repository import (
    obtener_sector_por_id,
)

sectores_api_bp = Blueprint('sectores_api', __name__, url_prefix='/api/v1')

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

@sectores_api_bp.route('/sectors', methods=['GET'])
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


@sectores_api_bp.route('/sectors/<int:sector_id>', methods=['GET'])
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