import math
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from datetime import date

from .autenticacion_api import token_requerido, api_permission_required
from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
)
from src.core.Repository.sectores_repository import (
    obtener_sector_por_id,
)
from src.core.Repository.pedido_repository import (
    crear_pedidos_con_detalles,
    eliminar_pedido_con_detalles,
    listar_pedidos_filtrados,
    obtener_pedido,
    obtener_pedido_por_id,
    reemplazar_detalles_de_pedido,
    fechas_con_pedido,
    totales_de_pedidos,
)
from src.core.Repository.detalle_pedido_repository import listar_detalles_con_persona

from src.core.models.pedido import Pedido
from src.core.models.enums import EstadoPedido, TipoComida

from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.pedido_service import armar_filas_pedido, armar_fechas_pedido

pedidos_api_bp = Blueprint('pedidos_api', __name__, url_prefix='/api/v1')

@pedidos_api_bp.route('/requests', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'crear')
def api_crear_pedido():
    """Crea pedidos nominados para el sector del Jefe de Servicio autenticado.

    Con periodicidad semanal o mensual crea un pedido por cada día libre del
    rango; los días en que el sector ya tenía pedido se informan como omitidos.
    """
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para realizar pedidos"}), 400

    sector = obtener_sector_por_id(usuario.sector_id)
    if sector is None or not sector.activo:
        return jsonify({"status": "error", "message": "El sector asignado está inactivo y no admite nuevos pedidos"}), 400

    datos = request.get_json() or {}

    fechas, mensaje = armar_fechas_pedido(datos)
    if mensaje:
        return jsonify({"status": "error", "message": mensaje}), 400

    comidas = datos.get("comidas")
    if not comidas:
        return jsonify({"status": "error", "message": "Falta el detalle de comidas"}), 400

    ocupadas = fechas_con_pedido(usuario.sector_id, fechas)
    libres = [f for f in fechas if f not in ocupadas]
    omitidos = [f.isoformat() for f in fechas if f in ocupadas]
    if not libres:
        return jsonify({
            "status": "error",
            "message": "Su sector ya tiene un pedido para todas las fechas indicadas",
            "omitidos": omitidos,
        }), 409

    lotes = []
    for fecha in libres:
        # Cada pedido necesita sus propias filas de detalle
        filas, mensaje = armar_filas_pedido(comidas, usuario)
        if mensaje:
            return jsonify({"status": "error", "message": mensaje}), 400
        pedido = Pedido(
            sector_id=usuario.sector_id,
            fecha=fecha,
            estado=EstadoPedido.confirmado.value,
            creado_por=usuario.id,
        )
        lotes.append((pedido, filas))

    try:
        crear_pedidos_con_detalles(lotes)
    except IntegrityError:
        return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para alguna de las fechas indicadas"}), 409

    return jsonify({
        "status": "success",
        "message": f"Se crearon {len(lotes)} pedido(s)",
        "creados": [
            {"id": p.id, "fecha": p.fecha.isoformat(), "estado": p.estado, "total_detalles": len(filas)}
            for p, filas in lotes
        ],
        "omitidos": omitidos,
    }), 201

@pedidos_api_bp.route('/requests/<int:request_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_obtener_pedido(request_id):
    """Devuelve el detalle de un pedido del sector del Jefe de Servicio."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a su sector"}), 403

    comidas = {}                 # personas por comida (lo pedido)
    totales_pedidos = {}         # cantidad por comida y tipo de menú
    totales_autorizados = {}     # lo mismo, solo lo autorizado

    for d, persona in listar_detalles_con_persona(pedido.id):
        comidas.setdefault(d.tipo_comida, []).append({
            "persona_id": persona.id,
            "nombre": persona.nombre,
            "apellido": persona.apellido,
            "dni": persona.dni,
            "tipo_menu_id": d.tipo_menu_id,
            "condicion": d.condicion,
        })

        menu = str(d.tipo_menu_id)
        por_menu = totales_pedidos.setdefault(d.tipo_comida, {})
        por_menu[menu] = por_menu.get(menu, 0) + 1

        if d.autorizado:
            por_menu_aut = totales_autorizados.setdefault(d.tipo_comida, {})
            por_menu_aut[menu] = por_menu_aut.get(menu, 0) + 1

    respuesta = {
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "comidas": comidas,
        "totales_pedidos": totales_pedidos,
    }

    # Solo si Alimentación ya lo revisó, se agrega lo autorizado (aparte, sin mezclar)
    if pedido.estado != EstadoPedido.confirmado.value:
        respuesta["totales_autorizados"] = totales_autorizados

    return jsonify(respuesta), 200


@pedidos_api_bp.route('/requests/<int:request_id>', methods=['PUT'])
@token_requerido
@api_permission_required('pedidos', 'editar')
def api_modificar_pedido(request_id):
    """Modifica un pedido en estado confirmado y recalcula Regular/Excepción."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)

    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a tu sector"}), 403
    if pedido.estado != EstadoPedido.confirmado.value:
        return jsonify({"status": "error", "message": "Solo se puede modificar un pedido pendiente de revisión"}), 409

    datos = request.get_json() or {}
    comidas = datos.get("comidas")
    if not comidas:
        return jsonify({"status": "error", "message": "Falta el detalle de comidas"}), 400
    nueva_fecha = pedido.fecha

    if datos.get("fecha"):
        try:
            nueva_fecha = date.fromisoformat(datos["fecha"])
        except (ValueError, TypeError):
            return jsonify({"status": "error", "message": "La fecha debe tener formato AAAA-MM-DD"}), 400
        if nueva_fecha != pedido.fecha and nueva_fecha < date.today():
            return jsonify({"status": "error", "message": "No se puede mover un pedido a una fecha pasada"}), 400
        existente = obtener_pedido(usuario.sector_id, nueva_fecha)
        if existente and existente.id != pedido.id:
            return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para esa fecha"}), 409
    filas, mensaje = armar_filas_pedido(comidas, usuario)
    if mensaje:
        return jsonify({"status": "error", "message": mensaje}), 400
    pedido.fecha = nueva_fecha
    reemplazar_detalles_de_pedido(pedido, filas)

    return jsonify({
        "status": "success",
        "message": "Pedido modificado con éxito",
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "total_detalles": len(filas)
    }), 200


@pedidos_api_bp.route('/requests/<int:request_id>', methods=['DELETE'])
@token_requerido
@api_permission_required('pedidos', 'eliminar')
def api_eliminar_pedido(request_id):
    """Elimina un pedido en estado confirmado."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a su sector"}), 403
    if pedido.estado != EstadoPedido.confirmado.value:
        return jsonify({"status": "error", "message": "Solo se puede eliminar un pedido pendiente de revisión"}), 409

    eliminar_pedido_con_detalles(pedido)
    return "", 204


@pedidos_api_bp.route('/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_listar_pedidos():
    """Lista los pedidos del sector del Jefe de Servicio con filtros y paginación."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para consultar pedidos"}), 400

    filtros = {}
    try:
        if request.args.get("fecha_desde"):
            filtros["fecha_desde"] = date.fromisoformat(request.args["fecha_desde"])
        if request.args.get("fecha_hasta"):
            filtros["fecha_hasta"] = date.fromisoformat(request.args["fecha_hasta"])
    except ValueError:
        return jsonify({"status": "error", "message": "Las fechas deben tener formato AAAA-MM-DD"}), 400

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return jsonify({"status": "error", "message": f"Estado inválido: {estado}"}), 400
        filtros["estado"] = estado

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    pagina = max(request.args.get("page", 1, type=int), 1)
    por_pagina = obtener_items_por_pagina()

    pedidos, total = listar_pedidos_filtrados(usuario.sector_id, filtros, pagina, por_pagina)

    # {pedido_id: {comida: {menu: cantidad}}}
    totales = {}
    for pedido_id, comida, menu, cantidad in totales_de_pedidos([p.id for p in pedidos], filtros):
        totales.setdefault(pedido_id, {}).setdefault(comida, {})[str(menu)] = cantidad

    return jsonify({
        "data": [{
            "id": p.id,
            "fecha": p.fecha.isoformat(),
            "estado": p.estado,
            "totales_pedidos": totales.get(p.id, {})
        } for p in pedidos],
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": math.ceil(total / por_pagina) if total else 1
        }
    }), 200