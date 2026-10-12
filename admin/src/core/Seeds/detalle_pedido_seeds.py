from datetime import date
from src.core.models.enums import TipoComida, Condicion, EstadoPedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.personal import Personal
from src.core.Repository.pedido_repository import obtener_pedido
from src.core.Repository.personal_repository import obtener_personal_por_dni, crear_personal
from src.core.Repository.cupo_repository import obtener_cupo
from src.core.database import db

TIPO_PERSONAL_FIJO = 2

# Detalles de los pedidos de prueba de pedido_seeds.py: (sector_id, días respecto de hoy) -> {comida: cantidad de personas}
# Las primeras N personas (N = cupo del sector) quedan Regular, el resto Excepción.
DETALLES_PRUEBA = {
    (1, -3): {TipoComida.almuerzo.value: 6, TipoComida.cena.value: 3},
    (1, -2): {TipoComida.desayuno.value: 4, TipoComida.almuerzo.value: 4},
    (1, -1): {TipoComida.almuerzo.value: 8, TipoComida.merienda.value: 5, TipoComida.cena.value: 4},
    (1, 1): {TipoComida.almuerzo.value: 5, TipoComida.cena.value: 2},
    (1, 2): {TipoComida.almuerzo.value: 15, TipoComida.desayuno.value: 3},  # 15 > cupo: algunos en Excepción
    (2, 1): {TipoComida.almuerzo.value: 1},
}

def run():
    pedido = obtener_pedido(sector_id=1, fecha=date.today())
    if pedido is None:
        return

    # Verificamos si ya hay detalles para no duplicar
    if db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).count() == 0:
        ana = obtener_personal_por_dni("30111222")
        luis = obtener_personal_por_dni("30333444")
        marta = obtener_personal_por_dni("30555666")

        esta_autorizado = pedido.estado == EstadoPedido.autorizado.value

        # Único bloque de inserción
        detalles = [
            {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": ana.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": esta_autorizado},
            {"pedido_id": pedido.id, "persona_id": luis.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": luis.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": esta_autorizado},
            {"pedido_id": pedido.id, "persona_id": marta.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": marta.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": False},
        ]
        
        for d in detalles:
            db.session.add(DetallePedido(**d))
        db.session.commit()