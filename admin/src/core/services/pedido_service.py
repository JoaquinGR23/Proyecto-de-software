"""Reglas de negocio de los pedidos: fechas, horario de corte, condición y orden de las solicitudes."""

from datetime import date, datetime, time, timedelta, timezone
import calendar

from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import TipoComida, Condicion
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.Repository.cupo_repository import obtener_cupo
from src.core.Repository.personal_repository import obtener_personal_por_id
from src.core.Repository.pedido_repository import sector_con_comida_de_persona, conflictos_de_personas
from src.core.services.validaciones import a_entero, validar_fecha_iso, validar_opcion

TIPO_PERSONAL_FIJO = 2  
TIPO_PERSONAL_RESIDENTE = 1 
HORA_CORTE_POR_DEFECTO = time(18, 0)  
ZONA_ARGENTINA = timezone(timedelta(hours=-3)) 
PERIODICIDADES = ("diaria", "semanal", "mensual")


class ConflictoPedido(Exception):
    """Un Residente ya tiene esa comida en esa fecha en el pedido de otro sector (409)."""


def _fecha_fin_pedido(desde, periodicidad):
    """Calcula el último día que cubre una carga según su periodicidad.

    Diaria: solo el día de inicio. Semanal: 7 días contando el de inicio.
    Mensual: hasta el día anterior al mismo día del mes siguiente (si ese
    día no existe, se usa el último del mes).
    """
    if periodicidad == "diaria":
        return desde
    if periodicidad == "semanal":
        return desde + timedelta(days=6)
    anio = desde.year + desde.month // 12
    mes = desde.month % 12 + 1
    dia = min(desde.day, calendar.monthrange(anio, mes)[1])
    return date(anio, mes, dia) - timedelta(days=1)


def obtener_horario_corte():
    """Devuelve el horario de corte configurado en Ajustes (18:00 si no hay ajustes)."""
    ajustes = obtener_ajustes()
    return ajustes.horario_corte if ajustes else HORA_CORTE_POR_DEFECTO


def validar_horario_corte(fechas):
    """Devuelve un mensaje con las fechas que ya pasaron o superaron su horario de corte, o None."""
    corte = obtener_horario_corte()
    ahora = datetime.now(ZONA_ARGENTINA).replace(tzinfo=None)
    vencidas = [f for f in fechas if ahora >= datetime.combine(f - timedelta(days=1), corte)]
    if vencidas:
        return "Ya pasó la fecha o el horario de corte para: " + ", ".join(f.isoformat() for f in vencidas)
    return None


def _fechas_excluidas(valores, fechas):
    """Valida excluded_dates (opcional): fechas ISO que estén dentro del rango de la carga.

    Devuelve (conjunto_de_fechas, None) o (None, mensaje_de_error).
    """
    if valores is None:
        return set(), None
    if not isinstance(valores, list):
        return None, "excluded_dates debe ser una lista de fechas"
    errores = {}
    excluidas = {validar_fecha_iso(errores, "excluded_dates", v, "Cada fecha excluida") for v in valores}
    if errores:
        return None, " ".join(errores.values())
    fuera = sorted(excluidas - set(fechas))
    if fuera:
        return None, "Hay fechas excluidas fuera del rango: " + ", ".join(f.isoformat() for f in fuera)
    return excluidas, None


def armar_fechas_pedido(datos):
    """Obtiene la lista de fechas que cubre una carga según su periodicidad.

    Recibe "periodicidad" (diaria por defecto) y "fecha", el día de inicio.
    El fin se calcula a partir de la periodicidad; si el cliente envía
    "fecha_hasta", debe coincidir con el calculado. Si envía "excluded_dates"
    (lista de fechas dentro del rango), esos días se saltean. No admite fechas pasadas.
    Devuelve (fechas, None) si está todo bien, o (None, mensaje_de_error).
    """
    errores = {}
    periodicidad = validar_opcion(errores, "periodicidad", datos.get("periodicidad", "diaria"),
                                  PERIODICIDADES, "La periodicidad", obligatorio=True)
    desde = validar_fecha_iso(errores, "fecha", datos.get("fecha"), "La fecha de inicio")
    if errores:
        return None, " ".join(errores.values())

    hasta = _fecha_fin_pedido(desde, periodicidad)
    if datos.get("fecha_hasta") and datos["fecha_hasta"] != hasta.isoformat():
        return None, (f"Una carga {periodicidad} que empieza el {desde.isoformat()} "
                      f"termina el {hasta.isoformat()}")

    dias = (hasta - desde).days + 1
    fechas = [desde + timedelta(days=i) for i in range(dias)]
    excluidas, mensaje = _fechas_excluidas(datos.get("excluded_dates"), fechas)
    if mensaje:
        return None, mensaje
    fechas = [f for f in fechas if f not in excluidas]
    if not fechas:
        return None, "No se pueden excluir todos los días de la carga"
    mensaje = validar_horario_corte(fechas)
    if mensaje:
        return None, mensaje
    return fechas, None


def buscar_conflictos_residentes(comidas, usuario, fechas):
    """Indica qué Residentes ya tienen alguna de esas comidas en otro sector en esas fechas.

    Devuelve una lista con un elemento por residente, comida y sector:
    {"persona", "tipo_comida", "sector", "fechas": [AAAA-MM-DD, ...]}.
    No modifica nada: sirve para avisar antes de confirmar el pedido.
    """
    pedidas = {}
    for tipo_comida, ids in comidas.items():
        if tipo_comida in [t.value for t in TipoComida] and isinstance(ids, list):
            pedidas[tipo_comida] = {i for i in map(a_entero, ids) if i is not None}
    persona_ids = set().union(*pedidas.values())
    if not persona_ids:
        return []

    conflictos = {}
    for persona_id, apellido, nombre, tipo_personal, tipo_comida, fecha, sector in conflictos_de_personas(
            persona_ids, fechas, usuario.sector_id):
        if tipo_personal != TIPO_PERSONAL_RESIDENTE or persona_id not in pedidas.get(tipo_comida, ()):
            continue
        item = conflictos.setdefault((persona_id, tipo_comida, sector), {
            "persona": f"{apellido}, {nombre}", "tipo_comida": tipo_comida, "sector": sector, "fechas": [],
        })
        item["fechas"].append(fecha.isoformat())
    return list(conflictos.values())


def armar_filas_pedido(comidas, usuario, fecha, orden_previo=None):
    """Valida las comidas y personas de un pedido y arma los DetallePedido.

    La condición (Regular / Excepción) se define según el cupo del sector:
    las primeras personas hasta llenar el cupo son Regular, el resto Excepción.
    orden_previo: {tipo_comida: [persona_id, ...]} con el orden en que ya estaban
    cargadas (solo en PUT): las que se mantienen conservan su lugar y las nuevas
    van al final. Una persona inactiva solo puede seguir si ya estaba en esa comida
    del pedido: no se puede sumar a una inactiva nueva.
    Devuelve (filas, None) si está todo bien, o (None, mensaje_de_error).
    Lanza ConflictoPedido si un Residente ya tiene esa comida en esa fecha en otro sector.
    """
    if not isinstance(comidas, dict):
        return None, "El detalle de comidas es inválido"

    tipos_validos = [t.value for t in TipoComida]
    filas = []

    for tipo_comida, ids in comidas.items():
        if tipo_comida not in tipos_validos:
            return None, f"Tipo de comida inválido: {tipo_comida}"
        ids = [a_entero(i) for i in ids] if isinstance(ids, list) else None
        if ids is None or None in ids or len(set(ids)) != len(ids):
            return None, f"La lista de {tipo_comida} es inválida o tiene personas repetidas"

        cupo = obtener_cupo(usuario.sector_id, tipo_comida)
        cantidad_cupo = cupo.cantidad if cupo else 0

        previo = (orden_previo or {}).get(tipo_comida, [])
        ids = [i for i in previo if i in ids] + [i for i in ids if i not in previo]

        for posicion, persona_id in enumerate(ids):
            persona = obtener_personal_por_id(persona_id)
            if persona is None:
                return None, f"La persona {persona_id} no existe"
            if not persona.activo and persona_id not in previo:
                return None, f"La persona {persona.nombre} {persona.apellido} está inactiva"
            if persona.tipo_personal_id == TIPO_PERSONAL_FIJO and persona.sector_id != usuario.sector_id:
                return None, f"El empleado {persona.nombre} {persona.apellido} no pertenece a tu sector"
            if persona.tipo_personal_id == TIPO_PERSONAL_RESIDENTE:
                sector = sector_con_comida_de_persona(persona.id, fecha, tipo_comida, usuario.sector_id)
                if sector:
                    raise ConflictoPedido(
                        f"{persona.nombre} {persona.apellido} ya tiene {tipo_comida} "
                        f"el {fecha.isoformat()} en el sector {sector}")

            condicion = Condicion.regular.value if posicion < cantidad_cupo else Condicion.excepcion.value
            filas.append(DetallePedido(
                persona_id=persona.id,
                tipo_comida=tipo_comida,
                tipo_menu_id=persona.tipo_menu_id,
                condicion=condicion,
                autorizado=False,
            ))
    if not filas:
        return None, "El pedido debe incluir al menos una persona"
    return filas, None
