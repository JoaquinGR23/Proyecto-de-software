from datetime import date
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error

from src.core.services.entrega_service import (
    registrar_entrega_multiple,
    obtener_detalle_entrega,
    listar_entregas_service,
    obtener_resumen_service,
)
from src.core.services.ajuste_service import obtener_items_por_pagina

entregas_api_bp = Blueprint('entregas_api', __name__, url_prefix='/api/v1')

@entregas_api_bp.route('/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def api_listar_entregas():
    """Lista las entregas registradas aplicando paginación y filtros opcionales."""

    filtros = request.args.to_dict()

    try:
        entregas, total, page, total_paginas = listar_entregas_service(filtros)
    except ValueError as e:
        return api_error(400, str(e))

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
@entregas_api_bp.route('/deliveries', methods=['POST'])
@token_requerido
@api_permission_required('entregas', 'crear')
def api_registrar_entrega():
    """Registra una entrega múltiple para una o varias personas en simultáneo."""
    datos = request.get_json(silent=True) or {}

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

    except Exception:
        # El manejador global de 500 para /api/ devolverá JSON
        raise


# ==========================================
# 3. GET /api/deliveries/{delivery_id} — Detalle
# ==========================================
@entregas_api_bp.route('/deliveries/<int:delivery_id>', methods=['GET'])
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
@entregas_api_bp.route('/deliveries/summary', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'resumen')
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