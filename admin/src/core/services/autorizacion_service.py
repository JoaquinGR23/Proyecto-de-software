from datetime import date
from src.core.Repository.pedido_repository import (
    listar_pedidos_filtrados_todos_sectores as repo_listar_todos,
    obtener_pedido_por_id as repo_obtener_por_id,
    totales_de_pedidos as repo_totales,
    autorizar_pedido_completo as repo_autorizar_completo,
    actualizar_pedido as repo_actualizar_pedido,
)
from src.core.Repository.detalle_pedido_repository import (
    listar_detalles_de_pedido as repo_listar_detalles,
    listar_detalles_con_persona as repo_listar_detalles_con_persona,
)
from src.core.models.enums import EstadoPedido, TipoComida, Condicion
from src.core.Repository.ajuste_repository import obtener_ajustes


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

    ajustes = obtener_ajustes()
    por_pagina = ajustes.items_por_pagina if ajustes else 25
    if por_pagina > 25:
        por_pagina = 25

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
        "comidas": comidas,
        "totales_pedidos": totales_pedidos,
        "totales_autorizados": totales_autorizados,
    }
    return data, []


def autorizar_pedido(pedido_id: int, solicitudes: list, usuario_id: int):
    """Autoriza un pedido completo. Devuelve (data, errores)."""
    errores = []

    pedido = repo_obtener_por_id(pedido_id)
    if pedido is None:
        return None, ["El pedido no existe"]

    if pedido.estado != EstadoPedido.confirmado.value:
        return None, [f"El pedido no está en estado confirmado (estado actual: {pedido.estado})"]

    if not solicitudes:
        return None, ["La lista de solicitudes es obligatoria"]

    # Validar estructura y recolectar ids
    ids_recibidos = set()
    for i, s in enumerate(solicitudes):
        if not isinstance(s, dict):
            errores.append(f"Solicitud #{i}: debe ser un objeto")
            continue
        if "id" not in s or "autorizado" not in s:
            errores.append(f"Solicitud #{i}: faltan campos 'id' y/o 'autorizado'")
            continue
        if not isinstance(s["autorizado"], bool):
            errores.append(f"Solicitud #{i}: 'autorizado' debe ser true o false")
            continue
        ids_recibidos.add(s["id"])

    if errores:
        return None, errores

    # Obtener ids reales del pedido
    detalles = repo_listar_detalles(pedido_id)
    ids_reales = {d.id for d in detalles}

    # Faltantes
    faltantes = ids_reales - ids_recibidos
    if faltantes:
        return None, [f"Faltan solicitudes para los siguientes detalle_ids: {sorted(faltantes)}"]

    # Ajenos
    ajenos = ids_recibidos - ids_reales
    if ajenos:
        return None, [f"Los siguientes detalle_ids no pertenecen a este pedido: {sorted(ajenos)}"]

    # Todo validado: llamar al repository (transacción única)
    ok, conflicto = repo_autorizar_completo(pedido_id, solicitudes, usuario_id)
    if not ok:
        return None, ["El pedido ya fue procesado por otro usuario (conflicto de concurrencia)"]

    # Re-leer pedido actualizado con totales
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
        "totales_pedidos": totales_p.get(pedido_actualizado.id, {}),
        "totales_autorizados": totales_a.get(pedido_actualizado.id, {}),
    }
    return data, []


def rechazar_pedido(pedido_id: int, motivo_rechazo: str | None, usuario_id: int):
    """Rechaza un pedido completo. Devuelve (data, errores)."""
    pedido = repo_obtener_por_id(pedido_id)
    if pedido is None:
        return None, ["El pedido no existe"]

    if pedido.estado != EstadoPedido.confirmado.value:
        return None, [f"El pedido no está en estado confirmado (estado actual: {pedido.estado})"]

    from datetime import datetime, timezone
    actualizado = repo_actualizar_pedido(
        pedido_id,
        estado=EstadoPedido.rechazado.value,
        revisado_por=usuario_id,
        revisado_en=datetime.now(timezone.utc),
        motivo_rechazo=motivo_rechazo,
    )

    data = {
        "id": actualizado.id,
        "fecha": actualizado.fecha.isoformat(),
        "estado": actualizado.estado,
        "revisado_por": actualizado.revisado_por,
        "revisado_en": actualizado.revisado_en.isoformat() if actualizado.revisado_en else None,
        "motivo_rechazo": actualizado.motivo_rechazo,
    }
    return data, []