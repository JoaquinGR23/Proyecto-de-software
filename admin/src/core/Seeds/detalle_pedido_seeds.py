from datetime import date
from src.core.models.enums import TipoComida, Condicion, EstadoPedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.Repository.pedido_repository import obtener_pedido
from src.core.Repository.personal_repository import obtener_personal_por_dni
from src.core.database import db

def run():
    """Crea detalles de pedido variados para hoy (desayuno, almuerzo, merienda y cena)."""
    pedido = obtener_pedido(sector_id=1, fecha=date.today())
    if pedido is None:
        return

    if db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).count() == 0:
        ana = obtener_personal_por_dni("30111222")
        luis = obtener_personal_por_dni("30333444")
        marta = obtener_personal_por_dni("30555666")
        carlos = obtener_personal_por_dni("30777888")

        if not (ana and luis and marta and carlos):
            return

        detalles = [
            # ANA (30111222): las 4 comidas autorizadas (desayuno se entregará en la semilla de entregas)
            {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": TipoComida.desayuno.value,
             "tipo_menu_id": ana.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": ana.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": TipoComida.merienda.value,
             "tipo_menu_id": ana.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": TipoComida.cena.value,
             "tipo_menu_id": ana.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},

            # LUIS (30333444): almuerzo, merienda y cena autorizados y pendientes
            {"pedido_id": pedido.id, "persona_id": luis.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": luis.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": luis.id, "tipo_comida": TipoComida.merienda.value,
             "tipo_menu_id": luis.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": luis.id, "tipo_comida": TipoComida.cena.value,
             "tipo_menu_id": luis.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},

            # MARTA (30555666): almuerzo NO autorizado (rojo) y merienda autorizada pendiente (verde)
            {"pedido_id": pedido.id, "persona_id": marta.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": marta.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": False},
            {"pedido_id": pedido.id, "persona_id": marta.id, "tipo_comida": TipoComida.merienda.value,
             "tipo_menu_id": marta.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},

            # CARLOS (30777888): EXCEPCIONES AUTORIZADAS en los 4 turnos (para demostrar excepción aprobada)
            {"pedido_id": pedido.id, "persona_id": carlos.id, "tipo_comida": TipoComida.desayuno.value,
             "tipo_menu_id": carlos.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": carlos.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": carlos.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": carlos.id, "tipo_comida": TipoComida.merienda.value,
             "tipo_menu_id": carlos.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": carlos.id, "tipo_comida": TipoComida.cena.value,
             "tipo_menu_id": carlos.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": True},
        ]

        for d in detalles:
            db.session.add(DetallePedido(**d))
        db.session.commit()
