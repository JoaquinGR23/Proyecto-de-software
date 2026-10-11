from src.core.models.detalle_pedido import DetallePedido
from src.core.models.pedido import Pedido
from src.core.models.enums import TipoComida, Condicion
from src.core.Repository.cupo_repository import obtener_cupo
from src.core.Repository.personal_repository import obtener_personal_por_id

TIPO_PERSONAL_FIJO = 2   # id de "Personal Fijo" en tipos_personal


def armar_filas_pedido(comidas, usuario):
    """Valida las comidas y personas de un pedido y arma los DetallePedido.

    La condición (Regular / Excepción) se define según el cupo del sector:
    las primeras personas hasta llenar el cupo son Regular, el resto Excepción.
    Devuelve (filas, None) si está todo bien, o (None, mensaje_de_error).
    """
    if not isinstance(comidas, dict):
        return None, "El detalle de comidas es inválido"

    tipos_validos = [t.value for t in TipoComida]
    filas = []

    for tipo_comida, ids in comidas.items():
        if tipo_comida not in tipos_validos:
            return None, f"Tipo de comida inválido: {tipo_comida}"
        if not isinstance(ids, list) or len(set(ids)) != len(ids):
            return None, f"La lista de {tipo_comida} es inválida o tiene personas repetidas"

        cupo = obtener_cupo(usuario.sector_id, tipo_comida)
        cantidad_cupo = cupo.cantidad if cupo else 0

        for posicion, persona_id in enumerate(ids):
            persona = obtener_personal_por_id(persona_id)
            if persona is None:
                return None, f"La persona {persona_id} no existe"
            if not persona.activo:
                return None, f"La persona {persona.nombre} {persona.apellido} está inactiva"
            if persona.tipo_personal_id == TIPO_PERSONAL_FIJO and persona.sector_id != usuario.sector_id:
                return None, f"El empleado {persona.nombre} {persona.apellido} no pertenece a tu sector"

            condicion = Condicion.regular.value if posicion < cantidad_cupo else Condicion.excepcion.value
            filas.append(DetallePedido(
                persona_id=persona.id,
                tipo_comida=tipo_comida,
                tipo_menu_id=persona.tipo_menu_id,
                condicion=condicion,
                autorizado=False,
            ))
    return filas, None

