"""Servicio de almuerzos de residentes: genera solicitudes de almuerzo ya autorizadas."""
import logging
from datetime import date, timedelta

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import TipoComida
from src.core.Repository import almuerzos_residentes_repository as repo
from src.core.Repository.pedido_repository import obtener_pedido, sector_con_comida_de_persona
from src.core.Repository.sectores_repository import obtener_sector_por_nombre
from src.core.Repository.tipos_personal_repository import obtener_tipo_personal_por_nombre
from src.core.services.validaciones import a_entero, validar_fecha_iso

logger = logging.getLogger(__name__)

NOMBRE_SECTOR_RESIDENTES = "Residentes"
NOMBRE_TIPO_RESIDENTE = "Residente"
# Los residentes no son Regular ni Excepción (no usan cupo): se guardan con su
# propia condición para poder informarlos aparte en los resúmenes.
CONDICION_RESIDENTE = "Residente"


def _validar_entrada(datos):
    """Valida el cuerpo del pedido. Devuelve ((desde, hasta, excluidos), errores)."""
    if not isinstance(datos, dict):
        return None, {"body": "El cuerpo debe ser un objeto JSON."}

    errores = {}
    desde = validar_fecha_iso(errores, "fecha_desde", datos.get("fecha_desde"), "La fecha_desde")
    hasta = desde
    if datos.get("fecha_hasta"):
        hasta = validar_fecha_iso(errores, "fecha_hasta", datos["fecha_hasta"], "La fecha_hasta")

    if not errores:
        if desde > hasta:
            errores["rango_fechas"] = "fecha_desde no puede ser posterior a fecha_hasta."
        elif desde < date.today():
            errores["fecha_desde"] = "No se pueden generar almuerzos para fechas pasadas."

    excluidos = set()
    crudo = datos.get("excluir_person_ids", [])
    if not isinstance(crudo, list):
        errores["excluir_person_ids"] = "Debe ser una lista de person_id."
    else:
        ids = [
            a_entero(i) if isinstance(i, (int, str)) and not isinstance(i, bool) else None
            for i in crudo
        ]
        if None in ids:
            errores["excluir_person_ids"] = "Todos los elementos deben ser person_id numéricos."
        else:
            excluidos = set(ids)

    if errores:
        return None, errores
    return (desde, hasta, excluidos), None


def _omitido(persona, fecha, motivo):
    """Arma el registro de una persona omitida con el motivo."""
    return {
        "person_id": persona.id,
        "apellido": persona.apellido,
        "nombre": persona.nombre,
        "fecha": fecha.isoformat(),
        "motivo": motivo,
    }


def generar_almuerzos_residentes(datos, usuario_id):
    """Genera el almuerzo ya autorizado de los residentes activos para una fecha o rango.

    Los almuerzos se registran en el pedido de cada fecha del sector Residentes
    (si ese pedido ya existe, solo se agregan los residentes que faltan) y no
    consumen cupos. Se omite a quienes ya tengan almuerzo ese día, en otro
    sector o ya generado. Devuelve (resultado, errores); errores es un dict
    por campo si la entrada es inválida (400). Si la base falla al guardar,
    errores trae "conflicto" (409: otro usuario tocó los mismos pedidos) o
    "error_guardado" (500); el repositorio ya deshizo la transacción.
    """
    entrada, errores = _validar_entrada(datos)
    if errores:
        return None, errores
    desde, hasta, excluidos = entrada

    sector = obtener_sector_por_nombre(NOMBRE_SECTOR_RESIDENTES)
    if sector is None or not sector.activo:
        return None, {"sector": "No existe el sector Residentes o está inactivo."}

    tipo = obtener_tipo_personal_por_nombre(NOMBRE_TIPO_RESIDENTE)
    residentes = [] if tipo is None else [
        r for r in repo.listar_residentes_activos(tipo.id) if r.id not in excluidos
    ]

    almuerzo = TipoComida.almuerzo.value
    fechas = [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]
    lotes, omitidos, generados = [], [], 0

    for fecha in fechas:
        pedido = obtener_pedido(sector.id, fecha)
        ya_generados = repo.personas_con_almuerzo_en_pedido(pedido.id) if pedido else set()
        nuevos = []
        for persona in residentes:
            if persona.id in ya_generados:
                omitidos.append(_omitido(persona, fecha, "Ya tiene el almuerzo generado para esa fecha."))
                continue
            otro_sector = sector_con_comida_de_persona(persona.id, fecha, almuerzo, sector.id)
            if otro_sector:
                omitidos.append(_omitido(persona, fecha, f"Ya tiene almuerzo en el sector {otro_sector}."))
                continue
            if persona.tipo_menu_id is None:
                omitidos.append(_omitido(persona, fecha, "No tiene tipo de menú asignado."))
                continue
            nuevos.append(DetallePedido(
                persona_id=persona.id,
                tipo_comida=almuerzo,
                tipo_menu_id=persona.tipo_menu_id,
                condicion=CONDICION_RESIDENTE,
                autorizado=True,
            ))
        generados += len(nuevos)
        lotes.append((fecha, pedido, nuevos))

    try:
        repo.guardar_almuerzos(sector.id, usuario_id, lotes)
    except IntegrityError:
        logger.warning("Conflicto al generar almuerzos de residentes rango=%s..%s", desde, hasta, exc_info=True)
        return None, {
            "conflicto": "Los pedidos de Residentes cambiaron mientras se generaban los almuerzos. Volvé a intentarlo."
        }
    except SQLAlchemyError:
        logger.exception("Error al guardar los almuerzos de residentes rango=%s..%s", desde, hasta)
        return None, {"error_guardado": "No se pudieron guardar los almuerzos de residentes. Intentá nuevamente."}
    logger.info(
        "Almuerzos de residentes: usuario=%s rango=%s..%s generados=%s omitidos=%s",
        usuario_id, desde, hasta, generados, len(omitidos),
    )
    return {
        "sector_id": sector.id,
        "fecha_desde": desde.isoformat(),
        "fecha_hasta": hasta.isoformat(),
        "generados": generados,
        "omitidos": omitidos,
    }, None