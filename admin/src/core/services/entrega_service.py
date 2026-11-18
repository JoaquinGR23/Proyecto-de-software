import re
from datetime import date
from src.core.Repository import entrega_repository
from src.core.Repository.menu_repository import obtener_tipo_menu_por_id
from src.core.Repository.personal_repository import obtener_personal_por_id
from src.core.models.enums import TipoComida
from src.core.services.validaciones import (
    a_entero, calcular_total_paginas, validar_entero, validar_fecha_iso,
    validar_opcion, validar_pagina,
)
from sqlalchemy.exc import IntegrityError
import logging
from src.core.services.ajuste_service import obtener_items_por_pagina

def listar_entregas_service(filtros):
    """Lista entregas con filtros y paginación. Devuelve (entregas, total, page, total_paginas)."""
    errores = {}
    page = validar_pagina(errores, filtros.get('page'))
    fecha = validar_fecha_iso(errores, "fecha", filtros.get('fecha'),
                              "El parámetro fecha", obligatorio=False)
    sector_raw = filtros.get('sector_id') or filtros.get('sector')
    sector_id = validar_entero(errores, "sector_id", sector_raw,
                               "El parámetro sector_id", obligatorio=False, minimo=1)
    if errores:
        raise ValueError(" ".join(errores.values()))
    per_page = obtener_items_por_pagina()

    entregas, total = entrega_repository.listar_entregas_con_filtros(
        fecha, filtros.get('tipo_comida'), sector_id, page, per_page)
    return entregas, total, page, calcular_total_paginas(total, per_page)

def registrar_entrega_multiple(data, usuario_actual_id):
    """Registra múltiples entregas de una sola vez, ya sea por detalle_pedido_ids o por person_ids + tipo_comida.
    Devuelve la entrega creada si todo es válido, o lanza ValueError/KeyError con un mensaje de error si algo falla.
    """
    logger = logging.getLogger("entrega_service.registrar_entrega_multiple")

    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la petición debe ser un objeto JSON.")

    detalle_ids_raw = data.get('detalle_pedido_ids')
    person_ids_raw = data.get('person_ids')

    detalles_a_validar = []  # lista de tuplas (DetallePedido, Pedido, Personal)
    personas_involucradas = set()

    # lista de detalle_pedido_ids (permite distintas personas y comidas juntas)
    if detalle_ids_raw is not None:
        if not isinstance(detalle_ids_raw, list) or not detalle_ids_raw:
            raise ValueError("detalle_pedido_ids debe ser una lista no vacía.")
        detalle_ids = [a_entero(did) for did in detalle_ids_raw]
        if None in detalle_ids or len(set(detalle_ids)) != len(detalle_ids):
            raise ValueError("detalle_pedido_ids contiene valores inválidos o duplicados.")

        filas = entrega_repository.obtener_detalles_pedido_por_ids(detalle_ids)
        if len(filas) != len(detalle_ids):
            raise ValueError("Uno o más detalles de pedido solicitados no existen.")

        for dp, pedido, persona in filas:
            detalles_a_validar.append((dp, pedido, persona))
            personas_involucradas.add(persona.id)

    # person_ids + tipo_comida
    elif person_ids_raw is not None:
        if not isinstance(person_ids_raw, list) or not person_ids_raw:
            raise ValueError("Debe incluir al menos una persona para registrar la entrega.")
        person_ids_int = [a_entero(pid) for pid in person_ids_raw]
        if None in person_ids_int or len(set(person_ids_int)) != len(person_ids_int):
            raise ValueError("person_ids contiene valores inválidos o duplicados.")

        errores = {}
        tipo_comida = validar_opcion(
            errores, "tipo_comida", data.get('tipo_comida'),
            {e.value for e in TipoComida}, "tipo_comida", obligatorio=True
        )
        if errores:
            raise ValueError(" ".join(errores.values()))

        for p_id in person_ids_int:
            persona = obtener_personal_por_id(p_id)
            nombre_p = f"{persona.nombre} {persona.apellido}" if persona else f"ID {p_id}"
            dp = entrega_repository.buscar_autorizacion_hoy(p_id, tipo_comida)
            if not dp:
                raise ValueError(f"{nombre_p} no tiene autorización vigente para {tipo_comida} hoy.")
            detalles_a_validar.append((dp, dp.pedido, persona))
            personas_involucradas.add(p_id)
    else:
        raise ValueError("Debe enviar detalle_pedido_ids o person_ids.")

    # 1. Validar autorización, fecha actual y si ya fue entregada (409)
    hoy = date.today()
    for dp, pedido, persona in detalles_a_validar:
        nombre_p = f"{persona.nombre} {persona.apellido}"
        if pedido.fecha != hoy or pedido.estado != "autorizado" or not dp.autorizado:
            raise ValueError(f"{nombre_p} no tiene autorización vigente para {dp.tipo_comida} hoy.")
        if entrega_repository.verificar_ya_entregado(dp.id):
            raise KeyError(f"{nombre_p} ya tiene registrado el retiro de {dp.tipo_comida} para hoy.")

    # 2. Validar responsable (persona incluida o tercero)
    responsable_id_raw = data.get('responsable_id')
    tercero_raw = data.get('responsable_tercero')

    responsable_id_int = None
    tercero_limpio = None

    if responsable_id_raw is not None:
        responsable_id_int = a_entero(responsable_id_raw)
        if not responsable_id_int or responsable_id_int < 1:
            raise ValueError("responsable_id inválido.")
        if responsable_id_int not in personas_involucradas:
            raise ValueError("responsable_id debe corresponder a una de las personas incluidas en el retiro.")
        responsable = obtener_personal_por_id(responsable_id_int)
        if not responsable or not responsable.activo:
            raise ValueError("El responsable indicado no existe o no está activo.")
    elif tercero_raw is not None:
        if not isinstance(tercero_raw, dict):
            raise ValueError("responsable_tercero debe ser un objeto con dni, nombre y apellido.")
        dni = str(tercero_raw.get("dni", "")).strip()
        nombre = str(tercero_raw.get("nombre", "")).strip()
        apellido = str(tercero_raw.get("apellido", "")).strip()

        if not re.fullmatch(r"\d{7,8}", dni):
            raise ValueError("El DNI del responsable tercero debe tener 7 u 8 dígitos numéricos.")
        if not nombre or not apellido:
            raise ValueError("Nombre y apellido del responsable tercero son obligatorios.")
        tercero_limpio = {"dni": dni, "nombre": nombre, "apellido": apellido}
    else:
        if len(personas_involucradas) > 1:
            raise ValueError("Cuando el retiro incluye varias personas es obligatorio designar un responsable.")
        responsable_id_int = next(iter(personas_involucradas))

    # 3. Guardar entrega atómica (ignorando cualquier menú que haya enviado el cliente)
    try:
        return entrega_repository.guardar_entrega_con_detalles(
            entregado_por=usuario_actual_id,
            detalle_pedido_ids=[dp.id for dp, _, _ in detalles_a_validar],
            responsable_id=responsable_id_int,
            responsable_tercero=tercero_limpio
        )
    except IntegrityError as e:
        logger.warning("IntegrityError al registrar entrega: %s", e)
        raise KeyError("La entrega no pudo completarse porque una de las comidas ya fue retirada.")
    except Exception:
        logger.exception("Error inesperado al registrar entrega múltiple")
        raise


def obtener_detalle_entrega(delivery_id):
    '''Obtiene el detalle de una entrega por su ID. Devuelve None si no existe.'''
    return entrega_repository.obtener_entrega_por_id(delivery_id)


def obtener_resumen_service(filtros):
    """Obtiene un resumen de entregas para una fecha, tipo de comida y/o sector."""
    errores = {}
    fecha = validar_fecha_iso(errores, "fecha", filtros.get('fecha'),
                              "El parámetro fecha", obligatorio=False)
    sector_raw = filtros.get('sector_id') or filtros.get('sector')
    sector_id = validar_entero(errores, "sector_id", sector_raw,
                               "El parámetro sector_id", obligatorio=False, minimo=1)
    if errores:
        raise ValueError(" ".join(errores.values()))
    return entrega_repository.obtener_resumen_totales(
        fecha or date.today(), filtros.get('tipo_comida'), sector_id)
