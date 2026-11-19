from datetime import date, datetime, timezone
from src.core.Repository.pedido_repository import (
    listar_pedidos_filtrados_todos_sectores as repo_listar_todos,
    obtener_pedido_por_id as repo_obtener_por_id,
    totales_de_pedidos as repo_totales,
    autorizar_pedido_completo as repo_autorizar_completo,
    actualizar_pedido as repo_actualizar_pedido,
    obtener_fechas_con_conteo_pedidos,
    rechazar_pedido_completo
)
from src.core.Repository.detalle_pedido_repository import (
    listar_detalles_de_pedido as repo_listar_detalles,
    listar_detalles_con_persona as repo_listar_detalles_con_persona,
)

from src.core.Repository.detalle_entrega_repository import obtener_detalles_entregados_ids
from src.core.models.enums import EstadoPedido, TipoComida
from src.core.services.ajuste_service import obtener_items_por_pagina


def _validar_estado(estado: str | None) -> str | None:
    """Valida que el estado sea uno de los permitidos. Devuelve mensaje de error o None."""
    if estado is None:
        return None
    estados_validos = {e.value for e in EstadoPedido}
    if estado not in estados_validos:
        return f"Estado inválido: {estado}. Valores permitidos: {', '.join(sorted(estados_validos))}"
    return None


def _validar_tipo_comida(tipo_comida: str | None) -> str | None:
    """Valida que el tipo de comida sea uno de los permitidos. Devuelve mensaje de error o None."""
    if tipo_comida is None:
        return None
    if tipo_comida not in {t.value for t in TipoComida}:
        return f"Tipo de comida inválido: {tipo_comida}"
    return None


def listar_autorizaciones(filtros: dict, pagina: int):
    """Lista pedidos de todos los sectores para autorización. Devuelve (data, errores)."""
    errores = []

    err = _validar_estado(filtros.get("estado"))
    if err:
        errores.append(err)

    err = _validar_tipo_comida(filtros.get("tipo_comida"))
    if err:
        errores.append(err)

    if errores:
        return None, errores

    por_pagina = obtener_items_por_pagina()

    pedidos, total = repo_listar_todos(filtros, pagina, por_pagina)

    # Totales pedidos (todo)
    pedido_ids = [p.id for p in pedidos]
    totales_pedidos = {}
    for pid, comida, menu, cant in repo_totales(pedido_ids, filtros, solo_autorizados=False):
        totales_pedidos.setdefault(pid, {}).setdefault(comida, {})[str(menu)] = cant

    # Totales autorizados (solo autorizado=True)
    totales_autorizados = {}
    for pid, comida, menu, cant in repo_totales(pedido_ids, filtros, solo_autorizados=True):
        totales_autorizados.setdefault(pid, {}).setdefault(comida, {})[str(menu)] = cant

    data = {
        "data": [{
            "id": p.id,
            "fecha": p.fecha.isoformat(),
            "estado": p.estado,
            "sector_id": p.sector_id,
            "totales_pedidos": totales_pedidos.get(p.id, {}),
            "totales_autorizados": totales_autorizados.get(p.id, {}),
        } for p in pedidos],
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": (total + por_pagina - 1) // por_pagina if total else 1,
        }
    }
    return data, []


def obtener_detalle_autorizacion(pedido_id: int):
    """Detalle completo de un pedido para autorización. Devuelve (data, errores)."""
    pedido = repo_obtener_por_id(pedido_id)
    if pedido is None:
        return None, ["El pedido no existe"]

    # Detalles con persona
    detalles = repo_listar_detalles_con_persona(pedido_id)
    entregados_ids = obtener_detalles_entregados_ids([d.id for d, _ in detalles])

    comidas = {}
    totales_pedidos = {}
    totales_autorizados = {}

    for d, persona in detalles:
        comida_key = d.tipo_comida
        menu_key = str(d.tipo_menu_id)

        comidas.setdefault(comida_key, []).append({
            "detalle_id": d.id,
            "persona_id": persona.id,
            "nombre": persona.nombre,
            "apellido": persona.apellido,
            "dni": persona.dni,
            "tipo_menu_id": d.tipo_menu_id,
            "condicion": d.condicion,
            "autorizado": d.autorizado,
            "entregada": d.id in entregados_ids,
        })

        por_menu = totales_pedidos.setdefault(comida_key, {})
        por_menu[menu_key] = por_menu.get(menu_key, 0) + 1

        if d.autorizado:
            por_menu_aut = totales_autorizados.setdefault(comida_key, {})
            por_menu_aut[menu_key] = por_menu_aut.get(menu_key, 0) + 1

    data = {
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "sector_id": pedido.sector_id,
        "updated_at": pedido.updated_at.isoformat() if pedido.updated_at else None,
        "motivo_rechazo": pedido.motivo_rechazo,
        "comidas": comidas,
        "totales_pedidos": totales_pedidos,
        "totales_autorizados": totales_autorizados,
    }
    return data, []


def autorizar_pedido(pedido_id: int, solicitudes: list, updated_at_str: str | None, usuario_id: int):
    """Autoriza total o parcialmente los detalles de un pedido"""
    
    # 1. Existencia del recurso (404)
    pedido = repo_obtener_por_id(pedido_id)
    if pedido is None:
        return None, ["El pedido no existe"], 404

    # 2. Reglas de negocio según el estado actual en BD (409)
    # Se validan antes del body para rechazar de inmediato pedidos no modificables
    fecha_hoy = date.today()
    if pedido.fecha < fecha_hoy:
        return None, ["Los pedidos de días anteriores no pueden autorizarse ni corregirse"], 409

    if pedido.estado == EstadoPedido.rechazado.value:
        return None, ["Un pedido rechazado no puede autorizarse ni corregirse"], 409
    if pedido.estado == EstadoPedido.autorizado.value:  # o el nombre exacto de tu Enum
        return None, ["Un pedido ya autorizado no puede modificarse"], 409

    detalles = repo_listar_detalles(pedido_id)
    entregados_ids = obtener_detalles_entregados_ids([d.id for d in detalles])
    if entregados_ids:
        return None, ["No se puede modificar el pedido porque alguna de sus comidas ya fue entregada"], 409

    # 3. Validación de concurrencia optimista (400 / 409)
    if not updated_at_str:
        return None, ["El campo 'updated_at' es obligatorio para autorizar"], 400

    try:
        updated_at_recibido = datetime.fromisoformat(updated_at_str)
    except (ValueError, TypeError):
        return None, ["Formato de fecha u hora inválido en 'updated_at'"], 400

    if pedido.updated_at and pedido.updated_at.replace(tzinfo=None) != updated_at_recibido.replace(tzinfo=None):
        return None, ["El pedido ha sido modificado por otro usuario. Por favor revise la versión actual."], 409

    # 4. Validaciones del payload (solicitudes) (400)
    if not solicitudes:
        return None, ["La lista de solicitudes es obligatoria"], 400

    errores_payload = []
    ids_recibidos = set()
    for i, s in enumerate(solicitudes):
        if not isinstance(s, dict):
            errores_payload.append(f"Solicitud #{i}: debe ser un objeto")
            continue
        if "id" not in s or "autorizado" not in s:
            errores_payload.append(f"Solicitud #{i}: faltan campos 'id' y/o 'autorizado'")
            continue
        if not isinstance(s["autorizado"], bool):
            errores_payload.append(f"Solicitud #{i}: 'autorizado' debe ser true o false")
            continue
        ids_recibidos.add(s["id"])

    if errores_payload:
        return None, errores_payload, 400

    ids_reales = {d.id for d in detalles}
    if ids_reales - ids_recibidos:
        return None, ["Faltan solicitudes para algunos detalles del pedido"], 400
    if ids_recibidos - ids_reales:
        return None, ["Existen detalles enviados que no pertenecen al pedido"], 400

    # 5. Ejecutar la actualización en base de datos
    ok, conflicto = repo_autorizar_completo(pedido_id, solicitudes, usuario_id, updated_at_recibido)

    if not ok:
        return None, ["El pedido ha sido modificado por otro usuario. Por favor revise la versión actual."], 409

    # 6. Re-leer pedido actualizado y armar respuesta
    pedido_actualizado = repo_obtener_por_id(pedido_id)
    pedido_ids = [pedido_actualizado.id]

    totales_p = {}
    for pid, comida, menu, cant in repo_totales(pedido_ids, {}, solo_autorizados=False):
        totales_p.setdefault(pid, {}).setdefault(comida, {})[str(menu)] = cant

    totales_a = {}
    for pid, comida, menu, cant in repo_totales(pedido_ids, {}, solo_autorizados=True):
        totales_a.setdefault(pid, {}).setdefault(comida, {})[str(menu)] = cant

    data = {
        "id": pedido_actualizado.id,
        "fecha": pedido_actualizado.fecha.isoformat(),
        "estado": pedido_actualizado.estado,
        "revisado_por": pedido_actualizado.revisado_por,
        "revisado_en": pedido_actualizado.revisado_en.isoformat() if pedido_actualizado.revisado_en else None,
        "updated_at": pedido_actualizado.updated_at.isoformat() if pedido_actualizado.updated_at else None,
        "totales_pedidos": totales_p.get(pedido_actualizado.id, {}),
        "totales_autorizados": totales_a.get(pedido_actualizado.id, {}),
    }
    return data, [], 200

def rechazar_pedido(pedido_id: int, motivo_rechazo: str | None, usuario_id: int):
    """Rechaza un pedido completo (confirmado o autorizado). Devuelve (data, errores)."""
    pedido = repo_obtener_por_id(pedido_id)
    if pedido is None:
        return None, ["El pedido no existe"]

    # 1. Motivo obligatorio
    if not motivo_rechazo or not str(motivo_rechazo).strip():
        return None, ["El motivo de rechazo es obligatorio"]

    # 2. No pueden rechazarse pedidos ya rechazados
    if pedido.estado == EstadoPedido.rechazado.value:
        return None, ["El pedido ya se encuentra rechazado"]

    # 3. Solo se pueden rechazar pedidos en estado confirmado o autorizado
    estados_rechazables = {EstadoPedido.confirmado.value, EstadoPedido.autorizado.value}
    if pedido.estado not in estados_rechazables:
        return None, [f"El pedido no puede rechazarse desde su estado actual ({pedido.estado})"]

    # 4. No pueden rechazarse pedidos de días anteriores
    fecha_pedido = pedido.fecha.date() if isinstance(pedido.fecha, datetime) else pedido.fecha
    if fecha_pedido < date.today():
        return None, ["No se pueden rechazar pedidos de días anteriores"]

    # 5. No pueden rechazarse pedidos con comidas ya entregadas
    detalles = repo_listar_detalles(pedido_id)
    entregados_ids = obtener_detalles_entregados_ids([d.id for d in detalles])
    if entregados_ids:
        return None, ["No se puede rechazar el pedido porque alguna de sus comidas ya fue entregada"]

    actualizado = rechazar_pedido_completo(
        pedido_id=pedido_id,
        motivo_rechazo=motivo_rechazo.strip(),
        usuario_id=usuario_id,
    )
    if actualizado is None:
        return None, ["No se pudo rechazar el pedido porque su estado cambió. Por favor revise la versión actual."]

    data = {
        "id": actualizado.id,
        "fecha": actualizado.fecha.isoformat(),
        "estado": actualizado.estado,
        "revisado_por": actualizado.revisado_por,
        "revisado_en": actualizado.revisado_en.isoformat() if actualizado.revisado_en else None,
        "updated_at": actualizado.updated_at.isoformat() if actualizado.updated_at else None,
        "motivo_rechazo": actualizado.motivo_rechazo,
    }
    return data, []

def obtener_fechas_autorizacion(
    fecha_desde_str: str | None,
    fecha_hasta_str: str | None,
    sector_id: int | None = None,
    estado: str | None = None
):
    if not fecha_desde_str or not fecha_hasta_str:
        return None, ["Los parámetros 'fecha_desde' y 'fecha_hasta' son obligatorios."]

    try:
        fecha_desde = date.fromisoformat(fecha_desde_str.strip())
        fecha_hasta = date.fromisoformat(fecha_hasta_str.strip())
    except ValueError:
        return None, ["Formato de fecha inválido. Utilice AAAA-MM-DD."]

    if fecha_desde > fecha_hasta:
        return None, ["La fecha 'fecha_desde' no puede ser posterior a 'fecha_hasta'."]

    resultados = obtener_fechas_con_conteo_pedidos(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        sector_id=sector_id,
        estado=estado
    )

    return resultados, []