"""Endpoint de generación de almuerzos de residentes (Servicio de Alimentación)."""
from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error

from src.core.services.almuerzos_residentes_service import generar_almuerzos_residentes

almuerzos_residentes_api_bp = Blueprint('almuerzos_residentes_api', __name__, url_prefix='/api/v1')


@almuerzos_residentes_api_bp.route('/resident-lunches', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_generar_almuerzos_residentes():
    """Genera los almuerzos ya autorizados de los residentes activos para una fecha o rango.

    Responde 201 si generó almuerzos, 200 si no hubo nada nuevo, 400 si los parámetros son
    inválidos, 409 si hubo un conflicto al guardar y 500 si falló el guardado.
    """
    datos = request.get_json(silent=True)
    if datos is None:
        return api_error(400, "Body JSON obligatorio")

    resultado, errores = generar_almuerzos_residentes(datos, request.usuario_actual["user_id"])
    if errores:
        # Fallos de base de datos que informa el service: 409 (conflicto) y 500 (error al guardar)
        if "conflicto" in errores:
            return api_error(409, errores["conflicto"])
        if "error_guardado" in errores:
            return api_error(500, errores["error_guardado"])
        return api_error(400, "Parámetros inválidos", errors=errores)

    codigo = 201 if resultado["generados"] else 200
    return jsonify({"status": "success", "data": resultado}), codigo