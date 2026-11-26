from datetime import date, datetime
from flask import Blueprint, jsonify, request

from src.core.models.enums import EstadoPedido, TipoComida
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


def _leer_fecha(nombre):
    """Lee un parámetro de fecha YYYY-MM-DD. Devuelve (date | None, mensaje_de_error | None)."""
    texto = request.args.get(nombre, type=str)
    if not texto:
        return None, None
    try:
        return datetime.strptime(texto, '%Y-%m-%d').date(), None
    except ValueError:
        return None, f"Formato de fecha inválido en '{nombre}'. Use YYYY-MM-DD"


def _leer_entero(nombre):
    """Lee un parámetro entero. Devuelve (int | None, mensaje_de_error | None)."""
    texto = request.args.get(nombre, type=str)
    if not texto:
        return None, None
    try:
        return int(texto), None
    except ValueError:
        return None, f"El parámetro '{nombre}' debe ser un número entero"


def _leer_opcion(nombre, validos):
    """Lee un parámetro que debe ser uno de `validos`. Devuelve (str | None, mensaje_de_error | None)."""
    valor = request.args.get(nombre, type=str)
    if not valor:
        return None, None
    if valor not in validos:
        return None, f"Valor inválido en '{nombre}'. Opciones: {', '.join(sorted(validos))}"
    return valor, None


@comidas_autorizadas_api_bp.route('/authorized-meals', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def consultar_comidas_autorizadas_api():
    """
    Consulta el listado de comidas autorizadas/pedidas aplicando filtros opcionales.

    Query Params (todos opcionales, se combinan entre sí):
        fecha (str): Fecha de la comida en formato YYYY-MM-DD.
        fecha_desde, fecha_hasta (str): Rango de fechas YYYY-MM-DD (se envían juntas; no se combinan con 'fecha').
        dni (str): DNI del integrante del personal.
        nombre (str): Nombre o apellido del integrante del personal.
        sector (int): ID del sector a filtrar.
        tipo_comida (str): Tipo de comida (valores de TipoComida).
        tipo_menu_id (int): ID del tipo de menú.
        condicion (str): Condición de la solicitud (Regular o Excepción).
        solo_pendientes (bool): 'true' para traer solo las comidas pendientes.
        formato (str): Con "csv" exporta el listado completo (exige fecha_desde y fecha_hasta); lo valida
            exportacion_csv.py antes que los filtros de arriba.

    Respuestas:
        200 OK: Lista JSON con el detalle de las comidas autorizadas, personas y menús (o el archivo CSV).
        400 Bad Request: si algún filtro es inválido, o si no se envía ningún filtro.
    """

    # Exportación a CSV (formato=csv): listado completo, sin paginación. Lo resuelve exportacion_csv.py
    # (lee los filtros de request.args); devuelve None si no se pidió CSV y el endpoint sigue con su
    # respuesta JSON.
    respuesta_csv = exportar_comidas_autorizadas_csv()
    if respuesta_csv is not None:
        return respuesta_csv

    # 1. Captura y validación de los filtros (solo para el listado JSON)
    fecha, err_fecha = _leer_fecha('fecha')
    desde, err_desde = _leer_fecha('fecha_desde')
    hasta, err_hasta = _leer_fecha('fecha_hasta')
    sector_id, err_sector = _leer_entero('sector')
    tipo_menu_id, err_menu = _leer_entero('tipo_menu_id')
    tipo_comida, err_comida = _leer_opcion('tipo_comida', {t.value for t in TipoComida})

    error = next(
        (e for e in (err_fecha, err_desde, err_hasta, err_sector, err_menu, err_comida) if e),
        None,
    )
    if error:
        return api_error(400, error)

    # Reglas entre filtros
    if bool(desde) != bool(hasta):
        return api_error(400, "Envíe fecha_desde y fecha_hasta juntas")
    if desde and hasta and desde > hasta:
        return api_error(400, "fecha_desde no puede ser posterior a fecha_hasta")
    if fecha and desde:
        return api_error(400, "Use 'fecha' o el rango fecha_desde/fecha_hasta, no ambos")

    fecha_texto = request.args.get('fecha', type=str) or None  # el servicio la recibe como texto, como antes
    dni = request.args.get('dni', type=str) or None
    nombre = request.args.get('nombre', type=str) or None
    # TODO: validar contra el enum real de condición (y normalizar mayúsculas/acentos) si existe.
    condicion = request.args.get('condicion', type=str) or None
    solo_pendientes = request.args.get('solo_pendientes', 'false').lower() == 'true'

    # 2. Delegación a la capa de negocio/repositorio
    # Los parámetros nuevos son opcionales (por defecto None) para no romper a quien ya llama a este servicio.
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        fecha=fecha_texto,
        dni=dni,
        nombre=nombre,
        sector_id=sector_id,
        tipo_comida=tipo_comida,
        solo_pendientes=solo_pendientes,
        fecha_desde=desde,
        fecha_hasta=hasta,
        tipo_menu_id=tipo_menu_id,
        condicion=condicion,
    )

    if not exito:
        return api_error(400, mensaje_error)

    # 3. Formateo de respuesta JSON
    respuesta = [
        {
            "detalle_id": detalle.id,
            "pedido_id": pedido.id,
            "fecha": pedido.fecha.isoformat(),
            "sector_pedido": pedido.sector.nombre if getattr(pedido, "sector", None) else f"Sector {pedido.sector_id}",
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