from src.core.models.entrega import Entrega
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.Repository import entrega_repository
from src.core.Repository.personal_repository import obtener_personal_por_dni
from src.core.database import db
from sqlalchemy import select

def run():
    # 1. Verificar si ya existen entregas cargadas para no duplicar datos
    if entrega_repository.listar_entregas():
        return  

    # 2. Obtener a Ana para asignarla como la responsable física del retiro
    ana = obtener_personal_por_dni("30111222")
    if not ana:
        print("Advertencia: No se encontró a Ana. Corra primero las semillas de personal.")
        return

    # 3. Buscar un renglón de pedido de hoy que esté AUTORIZADO para usarlo de prueba
    stmt = select(DetallePedido).where(DetallePedido.autorizado == True)
    detalle_pedido_autorizado = db.session.scalar(stmt)

    if not detalle_pedido_autorizado:
        print("Advertencia: No hay pedidos autorizados cargados hoy. Corra primero las semillas de detalle_pedido.")
        return

    # 4. Crear la cabecera de la Entrega (según tu modelo real de Entrega)
    nueva_entrega = Entrega(
        entregado_por=1,        # ID del usuario simulado del Sector Comedor
        responsable_id=ana.id   # Ana pasa a retirar la vianda
    )
    entrega_guardada = entrega_repository.crear_entrega(nueva_entrega)
    db.session.flush()   # genera el id de la entrega

    nuevo_detalle_entrega = DetalleEntrega(
        entrega_id=entrega_guardada.id,
        detalle_pedido_id=detalle_pedido_autorizado.id
    )
    entrega_repository.crear_detalle_entrega(nuevo_detalle_entrega)
    db.session.commit()  # confirma entrega y detalle juntos
    
    print("Semilla de entregas y detalle_entregas cargada exitosamente con tu modelo real.")
