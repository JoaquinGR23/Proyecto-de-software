from datetime import date
from src.core.models.detalle_pedido import DetallePedido
from src.core.Repository.pedido_repository import obtener_pedido
from src.core.Repository.personal_repository import obtener_personal_por_dni
from src.core.database import db

def run():
    pedido = obtener_pedido(sector_id=1, fecha=date.today())
    if pedido is None:
        return

    if db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).count() > 0:
        return  # ya se cargó antes, no duplicar

    ana = obtener_personal_por_dni("30111222")
    luis = obtener_personal_por_dni("30333444")
    marta = obtener_personal_por_dni("30555666")

    detalles = [
        {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": "almuerzo",
         "tipo_menu_id": ana.tipo_menu_id, "condicion": "regular", "autorizado": True},
        {"pedido_id": pedido.id, "persona_id": luis.id, "tipo_comida": "almuerzo",
         "tipo_menu_id": luis.tipo_menu_id, "condicion": "regular", "autorizado": True},
        {"pedido_id": pedido.id, "persona_id": marta.id, "tipo_comida": "almuerzo",
         "tipo_menu_id": marta.tipo_menu_id, "condicion": "excepcion", "autorizado": False},
    ]
    for d in detalles:
        db.session.add(DetallePedido(**d))
    db.session.commit()