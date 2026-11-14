from src.core.Repository.ajuste_repository import obtener_ajustes, actualizar_ajustes
from src.core.models.ajuste import Ajustes
from src.core.services.validaciones import parsear_bool, validar_entero, validar_texto
from datetime import datetime

ITEMS_POR_PAGINA_MAX = 25


class AjusteValidationError(ValueError):
    def __init__(self, errors: dict):
        self.errors = errors
        super().__init__("; ".join(errors.values()))

def obtener_items_por_pagina() -> int:
    """Devuelve el tamaño de página efectivo: min(ajustes.items_por_pagina, 25).

    Si no existe fila de ajustes, devuelve 25 (default seguro).
    """
    ajustes = obtener_ajustes()
    if ajustes:
        return min(ajustes.items_por_pagina, ITEMS_POR_PAGINA_MAX)
    return ITEMS_POR_PAGINA_MAX


def editar_ajustes(datos: dict) -> Ajustes:
    """Edita los ajustes de la aplicación con los datos proporcionados. Valida los datos antes de actualizar."""
    errores = {}

    def add_error(campo, mensaje):
        if campo in errores:
            errores[campo] = errores[campo] + "; " + mensaje
        else:
            errores[campo] = mensaje

    if "items_por_pagina" in datos:
        ipp = validar_entero(
            errores, "items_por_pagina", datos["items_por_pagina"],
            "La cantidad de ítems por página", minimo=1, maximo=ITEMS_POR_PAGINA_MAX,
        )
        if ipp is not None:
            datos["items_por_pagina"] = ipp

    if "sitio_deshabilitado" in datos:
        datos["sitio_deshabilitado"] = parsear_bool(datos["sitio_deshabilitado"])

    if "mensaje_mantenimiento" in datos:
        mensaje = validar_texto(
            errores, "mensaje_mantenimiento", datos["mensaje_mantenimiento"],
            "El mensaje de mantenimiento",
        )
        if mensaje:
            datos["mensaje_mantenimiento"] = mensaje

    # Validación cruzada: si sitio_deshabilitado=True, mensaje_mantenimiento es obligatorio
    if datos.get("sitio_deshabilitado") is True and not datos.get("mensaje_mantenimiento"):
        errores["mensaje_mantenimiento"] = (
            "El mensaje de mantenimiento es obligatorio cuando el sitio está deshabilitado."
        )

    # Validación de horarios de comidas
    comidas = [
        ("desayuno", "desayuno_inicio", "desayuno_fin"),
        ("almuerzo", "almuerzo_inicio", "almuerzo_fin"),
        ("merienda", "merienda_inicio", "merienda_fin"),
        ("cena", "cena_inicio", "cena_fin"),
    ]
    articulo = {
        "desayuno": "el",
        "almuerzo": "el",
        "merienda": "la",
        "cena": "la",
    }
    prep_map = {
        "desayuno": "del desayuno",
        "almuerzo": "del almuerzo",
        "merienda": "de la merienda",
        "cena": "de la cena",
    }
    tiempos = {}
    for nombre, key_ini, key_fin in comidas:
        # presencia obligatoria
        ini_val = datos.get(key_ini)
        fin_val = datos.get(key_fin)
        if not ini_val or not fin_val:
            add_error(key_ini, f"Falta el inicio {prep_map[nombre]}")
            add_error(key_fin, f"Falta el fin {prep_map[nombre]}")
            continue
        try:
            ini = datetime.strptime(str(ini_val), "%H:%M").time()
            fin = datetime.strptime(str(fin_val), "%H:%M").time()
        except ValueError:
            add_error(key_ini, f"El inicio {prep_map[nombre]} no es una hora válida (HH:MM)")
            add_error(key_fin, f"El fin {prep_map[nombre]} no es una hora válida (HH:MM)")
            continue
        if fin <= ini:
            add_error(key_fin, f"La hora de fin {prep_map[nombre]} debe ser posterior a la de inicio")
        else:
            tiempos[nombre] = (ini, fin)
            datos[key_ini] = ini
            datos[key_fin] = fin

    # Validación horario de corte
    corte_val = datos.get("horario_corte")
    if not corte_val:
        add_error("horario_corte", "Falta el horario de corte")
    else:
        try:
            corte = datetime.strptime(str(corte_val), "%H:%M").time()
            datos["horario_corte"] = corte
        except ValueError:
            add_error("horario_corte", "El horario de corte no es una hora válida (HH:MM)")

    # Validación de solapamiento
    nombres = list(tiempos.keys())
    for i in range(len(nombres)):
        for j in range(i+1, len(nombres)):
            a = nombres[i]
            b = nombres[j]
            a_ini, a_fin = tiempos[a]
            b_ini, b_fin = tiempos[b]
            if a_ini < b_fin and b_ini < a_fin:
                msg_a = f"Se superpone con {articulo[b]} {b} ({b_ini.strftime('%H:%M')}-{b_fin.strftime('%H:%M')})"
                msg_b = f"Se superpone con {articulo[a]} {a} ({a_ini.strftime('%H:%M')}-{a_fin.strftime('%H:%M')})"
                add_error(f"{a}_fin", msg_a)
                add_error(f"{b}_fin", msg_b)

    if errores:
        raise AjusteValidationError(errores)


    ajustes = actualizar_ajustes(**datos)
    if ajustes is None:
        raise RuntimeError("No existe la fila de ajustes en la base de datos")

    return ajustes
