from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error

from src.core.services.almuerzos_residentes_service import generar_almuerzos_residentes

almuerzos_residentes_api_bp = Blueprint('almuerzos_residentes_api', __name__, url_prefix='/api/v1')


@almuerzos_residentes_api_bp.route('/resident-lunches', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_generar_almuerzos_residentes():
    """Genera los almuerzos ya autorizados de los residentes activos para una fecha o rango."""
    datos = request.get_json(silent=True)
    if datos is None:
        return api_error(400, "Body JSON obligatorio")

    resultado, errores = generar_almuerzos_residentes(datos, request.usuario_actual["user_id"])
    if errores:
        return api_error(400, "Parámetros inválidos", errors=errores)

    codigo = 201 if resultado["generados"] else 200
    return jsonify({"status": "success", "data": resultado}), codigo