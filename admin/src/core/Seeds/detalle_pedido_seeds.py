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

    personas_a_procesar = [
        (ana, "regular", True),
        (luis, "regular", True),
        (marta, "excepcion", False),
    ]

    for persona, condicion, autorizado in personas_a_procesar:
        # Validamos que la persona realmente exista en la BD antes de usar su ID
        if persona is not None:
            detalle = DetallePedido(
                pedido_id=pedido.id,
                persona_id=persona.id,
                tipo_comida="almuerzo",
                tipo_menu_id=persona.tipo_menu_id,
                condicion=condicion,
                autorizado=autorizado
            )
            db.session.add(detalle)
    db.session.commit()