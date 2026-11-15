from datetime import date
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error
from .exportacion_csv import exportar_comidas_autorizadas_csv

from src.core.Repository.pedido_repository import (
    obtener_comidas_autorizadas,
)
from src.core.services.personal_service import (
    obtener_personal_por_id
)

comidas_autorizadas_api_bp = Blueprint('comidas_autorizadas_api', __name__, url_prefix='/api/v1')

@comidas_autorizadas_api_bp.route('/authorized-meals', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def consultar_comidas_autorizadas_api():
    """
    Consulta el listado de comidas autorizadas/pedidas aplicando filtros opcionales.

    Query Params:
        fecha (str): Fecha de la comida en formato YYYY-MM-DD.
        dni (str): DNI del integrante del personal.
        nombre (str): Nombre o apellido del integrante del personal.
        sector (int): ID del sector a filtrar.
        tipo_comida (str): Tipo de comida.
        formato (str): opcional. Con "csv" exporta el listado completo (exige fecha_desde y fecha_hasta).

    Respuestas:
        200 OK: Lista JSON con el detalle de las comidas autorizadas, personas y menús.
        400 Bad Request: si no se envía ningún filtro
    """

    # Exportación a CSV (formato=csv): listado completo, sin paginación. Lo resuelve exportacion_csv.py;
    # devuelve None si no se pidió CSV y el endpoint sigue con su respuesta JSON.
    respuesta_csv = exportar_comidas_autorizadas_csv()
    if respuesta_csv is not None:
        return respuesta_csv

    # 1. Captura de parámetros HTTP
    fecha = request.args.get('fecha', type=str)
    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)
    sector_id = request.args.get('sector', type=int)
    tipo_comida = request.args.get('tipo_comida', type=str)
    solo_pendientes = request.args.get('solo_pendientes', 'false').lower() == 'true' 

    # Validar fecha si se proporciona
    if fecha:
        try:
            from datetime import datetime
            datetime.strptime(fecha, '%Y-%m-%d')
        except ValueError:
            return api_error(400, "Formato de fecha inválido. Use YYYY-MM-DD")

    # 2. Delegación a la capa de negocio/repositorio
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        fecha=fecha,
        dni=dni,
        nombre=nombre,
        sector_id=sector_id,
        tipo_comida=tipo_comida,
        solo_pendientes=solo_pendientes
    )

    if not exito:
        return api_error(400, mensaje_error)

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
            "entregado": detalle_entrega is not None
        }
        for detalle, pedido, persona, sector, tipo_menu, detalle_entrega in resultados
    ]

    return jsonify(respuesta), 200


@comidas_autorizadas_api_bp.route('/authorized-meals/<int:person_id>', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def consultar_comidas_autorizadas_persona_api(person_id):
    """
    Obtiene el historial de comidas autorizadas para una persona específica.

    Parámetros de URL:
        person_id (int): Identificador único de la persona.

    Query Params:
        fecha (str): Fecha específica a consultar (default: fecha actual)

    Respuestas:
        200 OK: Lista JSON con las comidas asociadas a la persona.
        404 Not Found: Si no se encuentra la persona con el ID especificado.
    """

    # 1. Validar que la persona existe
    persona, error = obtener_personal_por_id(person_id, request.usuario_actual)
    if error == "forbidden":
        return api_error(403, "No tiene permisos sobre esta persona")
    if not persona:
        return api_error(404, f"Persona con ID {person_id} no encontrada")

    # 2. Fecha por defecto: Hoy (YYYY-MM-DD)
    fecha_param = request.args.get('fecha', type=str)
    if not fecha_param:
        fecha_param = date.today().isoformat()
    else:
        try:
            from datetime import datetime
            datetime.strptime(fecha_param, '%Y-%m-%d')
        except ValueError:
            return api_error(400, "Formato de fecha inválido. Use YYYY-MM-DD")

    # 3. Reutilizamos la función del repositorio pasando person_id y fecha
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        person_id=person_id,
        fecha=fecha_param
    )

    if not exito:
        return api_error(400, mensaje_error)

    # 4. Estructurar respuesta para la persona en esa fecha
    comidas = []
    for detalle, pedido, persona_obj, sector, tipo_menu, detalle_entrega in resultados:
        comidas.append({
            "detalle_id": detalle.id,
            "pedido_id": pedido.id,
            "tipo_comida": detalle.tipo_comida,
            "tipo_menu": tipo_menu.nombre,
            "condicion": detalle.condicion,
            "entregado": detalle_entrega is not None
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