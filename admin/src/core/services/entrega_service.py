from datetime import date
from src.core.Repository import entrega_repository
from src.core.models.entrega import Entrega
from src.core.models.detalle_entrega import DetalleEntrega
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
    person_ids = data.get('person_ids', [])
    tipo_comida = data.get('tipo_comida')
    responsable_id = data.get('responsable_id')

    if not person_ids:
        raise ValueError("Debe incluir al menos una persona para registrar la entrega.")

    
    detalles_pedido_validos = []
    
    # 1. Validar estado de cada persona antes de guardar nada
    for p_id in person_ids:
        detalle_pedido = entrega_repository.buscar_autorizacion_hoy(p_id, tipo_comida)
        
        # ERROR 400: No existe el pedido para hoy o no fue autorizado por Alimentación
        if not detalle_pedido or not detalle_pedido.autorizado:
            raise ValueError(f"La persona con ID {p_id} no cuenta con autorización vigente para la comida '{tipo_comida}' hoy.")
            
        # ERROR 409: Ya existe en la tabla de entregas
        if entrega_repository.verificar_ya_entregado(detalle_pedido.id):
            raise KeyError(f"La comida para la persona con ID {p_id} ya fue entregada.")
            
        detalles_pedido_validos.append(detalle_pedido)
        
    # 2. Si todas son válidas, guardamos la cabecera de la Entrega
    nueva_entrega = Entrega(
        entregado_por=usuario_actual_id,
        responsable_id=responsable_id
    )
    entrega_guardada = entrega_repository.crear_entrega(nueva_entrega)
    
    # 3. Guardamos cada porción retirada en la tabla DetalleEntrega
    for dp in detalles_pedido_validos:
        nuevo_detalle_ent = DetalleEntrega(
            entrega_id=entrega_guardada.id,
            detalle_pedido_id=dp.id
        )
        entrega_repository.crear_detalle_entrega(nuevo_detalle_ent)
        
    return entrega_guardada

def obtener_detalle_entrega(delivery_id):
    return entrega_repository.obtener_entrega_por_id(delivery_id)

def obtener_resumen_service(filtros):
    fecha_str = filtros.get('fecha', str(date.today()))
    tipo_comida = filtros.get('tipo_comida')
    # Convertir string de query param a objeto date si es necesario
    fecha = date.fromisoformat(fecha_str) if isinstance(fecha_str, str) else fecha_str
    return entrega_repository.obtener_resumen_totales(fecha, tipo_comida)
