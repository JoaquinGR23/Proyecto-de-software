"""Endpoints de pedidos de comidas (/requests) para el Jefe de Servicio."""

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from datetime import date

from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error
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
from src.core.services.validaciones import calcular_total_paginas, leer_pagina, validar_fecha_iso
from src.core.services.pedido_service import (
    armar_filas_pedido, armar_fechas_pedido, buscar_conflictos_residentes, ConflictoPedido,
    validar_horario_corte,
)

pedidos_api_bp = Blueprint('pedidos_api', __name__, url_prefix='/api/v1')

@pedidos_api_bp.route('/requests', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'crear')
def api_crear_pedido():
    """Crea pedidos nominados para el sector del Jefe de Servicio autenticado.

    Con periodicidad semanal o mensual crea un pedido por cada día libre del
    rango; si algún día ya tiene pedido no se crea ninguno (409).
    """
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return api_error(400, "Ud. debe tener un sector asignado para realizar pedidos")

    sector = obtener_sector_por_id(usuario.sector_id)
    if sector is None or not sector.activo:
        return api_error(400, "El sector asignado está inactivo y no admite nuevos pedidos")

    datos = request.get_json() or {}

    fechas, mensaje = armar_fechas_pedido(datos)
    if mensaje:
        return api_error(400, mensaje)

    comidas = datos.get("comidas")
    if not comidas:
        return api_error(400, "Falta el detalle de comidas")

    ocupadas = fechas_con_pedido(usuario.sector_id, fechas)
    if ocupadas:
        conflictos = [
            {"fecha": f.isoformat(), "request_id": ocupadas[f]}
            for f in fechas if f in ocupadas
        ]
        return api_error(
            409,
            "Su sector ya tiene pedido en alguna de las fechas indicadas; no se registró ningún día",
            errors={"fechas": conflictos},
        )

    lotes = []
    for fecha in fechas:
        # Cada pedido necesita sus propias filas de detalle
        try:
            filas, mensaje = armar_filas_pedido(comidas, usuario, fecha)
        except ConflictoPedido as e:
            return api_error(409, str(e))
        if mensaje:
            return api_error(400, mensaje)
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
        return api_error(409, "Ya existe un pedido de su sector para alguna de las fechas indicadas")

    return jsonify({
        "status": "success",
        "message": f"Se crearon {len(lotes)} pedido(s)",
        "creados": [
            {"id": p.id, "fecha": p.fecha.isoformat(), "estado": p.estado, "total_detalles": len(filas)}
            for p, filas in lotes
        ],
    }), 201

@pedidos_api_bp.route('/requests/validation', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'crear')
def api_validar_pedido():
    """Avisa qué Residentes ya tienen comidas pedidas por otro sector en las fechas de la carga.

    Recibe lo mismo que POST /requests pero no crea nada. Devuelve la lista "conflictos"
    (vacía si se puede confirmar sin problemas).
    """
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return api_error(400, "Ud. debe tener un sector asignado para realizar pedidos")

    datos = request.get_json() or {}
    fechas, mensaje = armar_fechas_pedido(datos)
    if mensaje:
        return api_error(400, mensaje)

    comidas = datos.get("comidas")
    if not isinstance(comidas, dict):
        return api_error(400, "Falta el detalle de comidas")

    return jsonify({
        "status": "success",
        "conflictos": buscar_conflictos_residentes(comidas, usuario, fechas),
    }), 200


@pedidos_api_bp.route('/requests/<int:request_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_obtener_pedido(request_id):
    """Devuelve el detalle de un pedido del sector del Jefe de Servicio."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return api_error(404, "El pedido no existe")
    if pedido.sector_id != usuario.sector_id:
        return api_error(403, "El pedido no pertenece a su sector")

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
            "autorizado": d.autorizado,
            "activo": persona.activo,
            "tipo_personal_id": persona.tipo_personal_id,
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
        "updated_at": pedido.updated_at.isoformat(),
    }

    if pedido.estado == EstadoPedido.rechazado.value:
        respuesta["motivo_rechazo"] = pedido.motivo_rechazo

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
        return api_error(404, "El pedido no existe")
    if pedido.sector_id != usuario.sector_id:
        return api_error(403, "El pedido no pertenece a tu sector")
    if pedido.estado != EstadoPedido.confirmado.value:
        return api_error(409, "Solo se puede modificar un pedido pendiente de revisión")
    mensaje = validar_horario_corte([pedido.fecha])
    if mensaje:
        return api_error(400, mensaje)

    datos = request.get_json() or {}
    comidas = datos.get("comidas")
    if not comidas:
        return api_error(400, "Falta el detalle de comidas")
    nueva_fecha = pedido.fecha

    if datos.get("fecha"):
        errores = {}
        nueva_fecha = validar_fecha_iso(errores, "fecha", datos["fecha"], "La fecha")
        if errores:
            return api_error(400, " ".join(errores.values()))
        if nueva_fecha != pedido.fecha:
            mensaje = validar_horario_corte([nueva_fecha])
            if mensaje:
                return api_error(400, mensaje)
        existente = obtener_pedido(usuario.sector_id, nueva_fecha)
        if existente and existente.id != pedido.id:
            return api_error(409, "Ya existe un pedido de su sector para esa fecha")
    orden_previo = {}
    for d, _ in sorted(listar_detalles_con_persona(pedido.id), key=lambda x: x[0].id):
        orden_previo.setdefault(d.tipo_comida, []).append(d.persona_id)
    try:
        filas, mensaje = armar_filas_pedido(comidas, usuario, nueva_fecha, orden_previo)
    except ConflictoPedido as e:
        return api_error(409, str(e))
    if mensaje:
        return api_error(400, mensaje)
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
        return api_error(404, "El pedido no existe")
    if pedido.sector_id != usuario.sector_id:
        return api_error(403, "El pedido no pertenece a su sector")
    if pedido.estado != EstadoPedido.confirmado.value:
        return api_error(409, "Solo se puede eliminar un pedido pendiente de revisión")
    mensaje = validar_horario_corte([pedido.fecha])
    if mensaje:
        return api_error(400, mensaje)

    eliminar_pedido_con_detalles(pedido)
    return "", 204


@pedidos_api_bp.route('/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_listar_pedidos():
    """Lista los pedidos del sector del Jefe de Servicio con filtros y paginación."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return api_error(400, "Ud. debe tener un sector asignado para consultar pedidos")

    filtros = {}
    try:
        if request.args.get("fecha_desde"):
            filtros["fecha_desde"] = date.fromisoformat(request.args["fecha_desde"])
        if request.args.get("fecha_hasta"):
            filtros["fecha_hasta"] = date.fromisoformat(request.args["fecha_hasta"])
    except ValueError:
        return api_error(400, "Las fechas deben tener formato AAAA-MM-DD")

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return api_error(400, f"Tipo de comida inválido: {tipo_comida}")
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return api_error(400, f"Estado inválido: {estado}")
        filtros["estado"] = estado

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    pagina = leer_pagina(request.args.get("page"))
    por_pagina = obtener_items_por_pagina()

    pedidos, total = listar_pedidos_filtrados(usuario.sector_id, filtros, pagina, por_pagina)

    # {pedido_id: {comida: {menu: cantidad}}}
    # Los filtros de comida/menú solo eligen qué pedidos aparecen: los totales son los del pedido completo
    totales = {}
    for pedido_id, comida, menu, cantidad in totales_de_pedidos([p.id for p in pedidos], {}):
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
            "total_pages": calcular_total_paginas(total, por_pagina)
        }
    }), 200