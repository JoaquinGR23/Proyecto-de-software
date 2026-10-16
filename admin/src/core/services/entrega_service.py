from datetime import date
from src.core.Repository import entrega_repository
from src.core.database import db
from src.core.models.entrega import Entrega
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.personal import Personal
from src.core.models.tipo_menu import TipoMenu
from src.core.models.enums import TipoComida
from sqlalchemy.exc import IntegrityError
import logging
from src.core.services.ajuste_service import obtener_items_por_pagina

def listar_entregas_service(filtros):
    """Lista entregas con filtros y paginación. Devuelve (entregas, total, page, total_paginas)."""
    from src.core.services.cupo_validaciones import validar_page

    fecha = filtros.get('fecha')
    tipo_comida = filtros.get('tipo_comida')
    page, err_page = validar_page(filtros.get('page'))
    if err_page:
        raise ValueError(err_page.mensaje)
    per_page = obtener_items_por_pagina()

    entregas, total = entrega_repository.listar_entregas_con_filtros(fecha, tipo_comida, page, per_page)
    total_paginas = (total + per_page - 1) // per_page if total > 0 else 1
    return entregas, total, page, total_paginas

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
    tipo_comida = data.get('tipo_comida')
    responsable_id = data.get('responsable_id')
    tipo_menu_id = data.get('tipo_menu_id')

    if not person_ids or not isinstance(person_ids, list) or len(person_ids) == 0:
        raise ValueError("Debe incluir al menos una persona para registrar la entrega.")
    if len(set(person_ids)) != len(person_ids):
        raise ValueError("La lista de personas contiene IDs duplicados.")
    # Validar que todos sean enteros
    try:
        person_ids_int = [int(pid) for pid in person_ids]
    except (TypeError, ValueError):
        raise ValueError("person_ids debe contener solo enteros.")
    if not tipo_comida:
        raise ValueError("tipo_comida es requerido.")
    if tipo_comida not in [e.value for e in TipoComida]:
        raise ValueError(f"tipo_comida inválido. Valores permitidos: {[e.value for e in TipoComida]}.")
    if responsable_id is None:
        raise ValueError("responsable_id es requerido.")
    try:
        responsable_id_int = int(responsable_id)
    except (TypeError, ValueError):
        raise ValueError("responsable_id debe ser un entero.")

    # 1. Validar responsable antes de tocar la lógica de negocio
    responsable = db.session.get(Personal, responsable_id_int)
    if not responsable or not responsable.activo:
        raise ValueError("El responsable indicado no existe o no está activo.")

    # 2. Validar tipo_menu_id opcional
    if tipo_menu_id is not None:
        try:
            tipo_menu_id_int = int(tipo_menu_id)
        except (TypeError, ValueError):
            raise ValueError("tipo_menu_id debe ser un entero.")
        menu_exists = db.session.get(TipoMenu, tipo_menu_id_int) is not None
        if not menu_exists:
            raise ValueError(f"tipo_menu_id {tipo_menu_id_int} no existe.")
    else:
        tipo_menu_id_int = None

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
        nueva_entrega = Entrega(
            entregado_por=usuario_actual_id,
            responsable_id=responsable_id_int
        )
        entrega_repository.crear_entrega(nueva_entrega)
        db.session.flush()  # obtener id

        for dp in detalles_pedido_validos:
            nuevo_detalle = DetalleEntrega(
                entrega_id=nueva_entrega.id,
                detalle_pedido_id=dp.id
            )
            entrega_repository.crear_detalle_entrega(nuevo_detalle)

        db.session.commit()
        return nueva_entrega
    except IntegrityError as e:
        db.session.rollback()
        logger.warning("IntegrityError al registrar entrega: %s", e)
        raise KeyError("La entrega no pudo completarse por conflicto de integridad.")
    except Exception as e:
        db.session.rollback()
        logger.exception("Error inesperado al registrar entrega múltiple")
        raise

def obtener_detalle_entrega(delivery_id):
    return entrega_repository.obtener_entrega_por_id(delivery_id)

def obtener_resumen_service(filtros):
    fecha_str = filtros.get('fecha', str(date.today()))
    tipo_comida = filtros.get('tipo_comida')
    # Convertir string de query param a objeto date si es necesario
    fecha = date.fromisoformat(fecha_str) if isinstance(fecha_str, str) else fecha_str
    return entrega_repository.obtener_resumen_totales(fecha, tipo_comida)
