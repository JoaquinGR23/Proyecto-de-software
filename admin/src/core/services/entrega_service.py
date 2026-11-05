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
    if errores:
        raise ValueError(" ".join(errores.values()))
    per_page = obtener_items_por_pagina()

    entregas, total = entrega_repository.listar_entregas_con_filtros(
        fecha, filtros.get('tipo_comida'), page, per_page)
    return entregas, total, page, calcular_total_paginas(total, per_page)

def registrar_entrega_multiple(data, usuario_actual_id):
    """Registra una entrega múltiple de forma atómica con validaciones completas.

    Valida cuerpo, responsable activo, tipo de comida, menú opcional y
    pre-chequea entregas previas. Crea Entrega y DetalleEntrega en una sola
    transacción.
    """
    logger = logging.getLogger("entrega_service.registrar_entrega_multiple")

    # 0. Validación de cuerpo básico
    if not isinstance(data, dict):
        raise ValueError("El cuerpo de la petición debe ser un objeto JSON.")
    person_ids = data.get('person_ids')
    if not isinstance(person_ids, list) or not person_ids:
        raise ValueError("Debe incluir al menos una persona para registrar la entrega.")
    person_ids_int = [a_entero(pid) for pid in person_ids]
    if None in person_ids_int:
        raise ValueError("person_ids debe contener solo enteros.")
    if len(set(person_ids_int)) != len(person_ids_int):
        raise ValueError("La lista de personas contiene IDs duplicados.")

    errores = {}
    tipo_comida = validar_opcion(errores, "tipo_comida", data.get('tipo_comida'),
                                 {e.value for e in TipoComida}, "tipo_comida", obligatorio=True)
    responsable_id_int = validar_entero(errores, "responsable_id", data.get('responsable_id'),
                                        "responsable_id", minimo=1)
    tipo_menu_id_int = validar_entero(errores, "tipo_menu_id", data.get('tipo_menu_id'),
                                      "tipo_menu_id", minimo=1, obligatorio=False)
    if errores:
        raise ValueError(" ".join(errores.values()))

    # 1. Validar responsable antes de tocar la lógica de negocio
    responsable = obtener_personal_por_id(responsable_id_int)
    if not responsable or not responsable.activo:
        raise ValueError("El responsable indicado no existe o no está activo.")

    # 2. Validar que tipo_menu_id exista (si se envió)
    if tipo_menu_id_int is not None and obtener_tipo_menu_por_id(tipo_menu_id_int) is None:
        raise ValueError(f"tipo_menu_id {tipo_menu_id_int} no existe.")

    detalles_pedido_validos = []

    # 3. Validar cada persona: autorización, menú opcional y ya entregado
    for p_id in person_ids_int:
        detalle_pedido = entrega_repository.buscar_autorizacion_hoy(p_id, tipo_comida)
        if not detalle_pedido or not detalle_pedido.autorizado:
            raise ValueError(f"La persona con ID {p_id} no cuenta con autorización vigente para la comida '{tipo_comida}' hoy.")
        if tipo_menu_id_int is not None and detalle_pedido.tipo_menu_id != tipo_menu_id_int:
            raise ValueError(f"La persona con ID {p_id} tiene menú autorizado distinto al solicitado.")
        if entrega_repository.verificar_ya_entregado(detalle_pedido.id):
            raise KeyError(f"La comida para la persona con ID {p_id} ya fue entregada.")
        detalles_pedido_validos.append(detalle_pedido)

    # 4. Transacción atómica
    try:
        return entrega_repository.guardar_entrega_con_detalles(
            usuario_actual_id, responsable_id_int,
            [dp.id for dp in detalles_pedido_validos])
    except IntegrityError as e:
        logger.warning("IntegrityError al registrar entrega: %s", e)
        raise KeyError("La entrega no pudo completarse por conflicto de integridad.")
    except Exception:
        logger.exception("Error inesperado al registrar entrega múltiple")
        raise


def obtener_detalle_entrega(delivery_id):
    '''Obtiene el detalle de una entrega por su ID. Devuelve None si no existe.'''
    return entrega_repository.obtener_entrega_por_id(delivery_id)


def obtener_resumen_service(filtros):
    '''
    Obtiene un resumen de entregas para una fecha y tipo de comida específicos.
    '''
    errores = {}
    fecha = validar_fecha_iso(errores, "fecha", filtros.get('fecha'),
                              "El parámetro fecha", obligatorio=False)
    if errores:
        raise ValueError(errores["fecha"])
    return entrega_repository.obtener_resumen_totales(
        fecha or date.today(), filtros.get('tipo_comida'))