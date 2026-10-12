from datetime import date, timedelta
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

    if db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).count() == 0:
        ana = obtener_personal_por_dni("30111222")
        luis = obtener_personal_por_dni("30333444")
        marta = obtener_personal_por_dni("30555666")
        carlos = obtener_personal_por_dni("30777888")
        lucia = obtener_personal_por_dni("30999000")

        detalles = [
            {"pedido_id": pedido.id, "persona_id": ana.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": ana.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": luis.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": luis.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": marta.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": marta.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": False},

            {"pedido_id": pedido.id, "persona_id": carlos.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": carlos.tipo_menu_id, "condicion": Condicion.regular.value, "autorizado": True},
            {"pedido_id": pedido.id, "persona_id": lucia.id, "tipo_comida": TipoComida.almuerzo.value,
             "tipo_menu_id": lucia.tipo_menu_id, "condicion": Condicion.excepcion.value, "autorizado": True},
        ]
        for d in detalles:
            db.session.add(DetallePedido(**d))
        db.session.commit()

    _cargar_detalles_prueba()


def _persona_fija(dni, nombre, apellido, sector_id, tipo_menu_id):
    return obtener_personal_por_dni(dni) or crear_personal(Personal(
        dni=dni, nombre=nombre, apellido=apellido, tipo_personal_id=TIPO_PERSONAL_FIJO,
        sector_id=sector_id, tipo_menu_id=tipo_menu_id, activo=True))


def _cargar_detalles_prueba():
    # Personas del sector 1: Ana y Marta (personal_seeds) + 12 nuevas + Luis (residente) = 15
    personas = {
        1: [obtener_personal_por_dni("30111222"), obtener_personal_por_dni("30555666")]
           + [_persona_fija(f"307000{i:02d}", f"Persona{i}", "Prueba", 1, (i % 3) + 1) for i in range(1, 13)]
           + [obtener_personal_por_dni("30333444")],
        2: [_persona_fija("30800001", "Pablo", "Sector2", 2, 1)],
    }

    for (sector_id, dias), comidas in DETALLES_PRUEBA.items():
        pedido = obtener_pedido(sector_id=sector_id, fecha=date.today() + timedelta(days=dias))
        if pedido is None or db.session.query(DetallePedido).filter_by(pedido_id=pedido.id).count() > 0:
            continue

        for comida, cantidad_personas in comidas.items():
            cupo = obtener_cupo(sector_id, comida)
            cupo_cantidad = cupo.cantidad if cupo else 0
            for posicion, persona in enumerate(personas[sector_id][:cantidad_personas]):
                regular = posicion < cupo_cantidad
                db.session.add(DetallePedido(
                    pedido_id=pedido.id,
                    persona_id=persona.id,
                    tipo_comida=comida,
                    tipo_menu_id=persona.tipo_menu_id,
                    condicion=Condicion.regular.value if regular else Condicion.excepcion.value,
                    autorizado=(pedido.estado == EstadoPedido.autorizado.value and regular),
                ))
        db.session.commit()
