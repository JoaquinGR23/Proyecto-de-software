import csv
from datetime import date
import io
import re


from src.core.database import db
from src.core.models.personal import Personal
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.tipo_menu import TipoMenu
from src.core.models.sectores import Sectores
from src.core.Repository import personal_repository
from src.core.Repository.usuarios_repository import obtener_usuario_por_id



# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
ROL_JEFE_SERVICIO = "Jefe de Servicio"
NOMBRES_RESIDENTE = {"residente", "residentes"}
NOMBRES_FIJO = {"personal fijo", "fijo"}

_VALORES_TRUE = {"true", "1", "si", "sí", "yes", "on"}
_VALORES_FALSE = {"false", "0", "no", "off"}
MAX_LONGITUD_NOMBRE = 100 

# ---------------------------------------------------------------------------
# Helpers de normalización (a nivel módulo, sin duplicar)
# ---------------------------------------------------------------------------
def _clean_str(val) -> str:
    """Elimina espacios al inicio y final de un valor, o retorna cadena vacía si es None."""
    return str(val).strip() if val is not None else ""


def _safe_int(val):
    """Convierte un valor a entero o retorna None si no es válido o está vacío."""
    try:
        return int(val) if val is not None and str(val).strip() != "" else None
    except (ValueError, TypeError):
        return None


def _parse_bool(val, default: bool = True) -> bool:
    """Interpreta un valor como booleano admitiendo cadenas, números o bool."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    texto = str(val).strip().lower()
    if texto in _VALORES_TRUE:
        return True
    if texto in _VALORES_FALSE:
        return False
    return default


def _normalizar_dni(dni: str) -> str:
    """Quita puntos y espacios de una cadena de DNI."""
    return re.sub(r"[.\s]", "", dni)


def _nombre_tipo(tipo) -> str:
    """Devuelve el nombre del tipo de personal en minúsculas y sin espacios."""
    return (tipo.nombre or "").strip().lower() if tipo else ""


def _es_residente(tipo) -> bool:
    """Verifica si el tipo de personal corresponde a un residente."""
    return _nombre_tipo(tipo) in NOMBRES_RESIDENTE


def _es_fijo(tipo) -> bool:
    """Verifica si el tipo de personal corresponde a personal fijo."""
    return _nombre_tipo(tipo) in NOMBRES_FIJO


def _es_jefe_servicio(usuario_actual: dict = None) -> bool:
    """Verifica si el usuario actual tiene el rol de Jefe de Servicio."""
    return bool(usuario_actual) and usuario_actual.get("rol") == ROL_JEFE_SERVICIO


def _sector_del_usuario(usuario_actual: dict = None):
    """Devuelve el ID del sector asignado al usuario logueado o None."""
    user_id = usuario_actual.get("user_id") if usuario_actual else None
    usuario_db = obtener_usuario_por_id(user_id) if user_id else None
    return usuario_db.sector_id if usuario_db else None


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------
def _validate_person_payload(
    payload: dict,
    session,
    existing_person: Personal = None,
    dnis_conocidos: set = None,
):
    """
    Valida los datos de entrada para la creación o edición de personal.

    Devuelve (es_valido, errores, datos_limpios).
    """
    errors = {}
    cleaned_data = {}

    if not isinstance(payload, dict):
        payload = {}

    # --- 1. Extraer campos ---
    dni = _normalizar_dni(_clean_str(payload.get("dni")))
    nombre = _clean_str(payload.get("nombre"))
    apellido = _clean_str(payload.get("apellido"))

    tipo_personal_id = _safe_int(payload.get("tipo_personal_id"))
    tipo_menu_id = _safe_int(payload.get("tipo_menu_id"))
    sector_id = _safe_int(payload.get("sector_id"))

    # --- 2. DNI ---
    if not dni:
        errors["dni"] = "El DNI es un campo obligatorio."
    elif not re.fullmatch(r"[0-9]{7,8}", dni):
        errors["dni"] = "El DNI debe contener entre 7 y 8 dígitos numéricos."
    else:
        if dnis_conocidos is not None:
            duplicado = dni in dnis_conocidos
        else:
            persona_existente = personal_repository.obtener_personal_por_dni(dni)
            duplicado = bool(persona_existente) and (
                not existing_person or persona_existente.id != existing_person.id
            )

        if duplicado:
            errors["dni_existente"] = "Ya existe una persona registrada con ese DNI."
        else:
            cleaned_data["dni"] = dni

    # --- 3. Nombre y apellido ---
    if not nombre:
        errors["nombre"] = "El nombre es un campo obligatorio."
    elif len(nombre) > MAX_LONGITUD_NOMBRE:
        errors["nombre"] = f"El nombre no puede superar los {MAX_LONGITUD_NOMBRE} caracteres."
    else:
        cleaned_data["nombre"] = nombre

    if not apellido:
        errors["apellido"] = "El apellido es un campo obligatorio."
    elif len(apellido) > MAX_LONGITUD_NOMBRE:
        errors["apellido"] = f"El apellido no puede superar los {MAX_LONGITUD_NOMBRE} caracteres."
    else:
        cleaned_data["apellido"] = apellido

    # --- 4. Tipo de personal ---
    tipo_personal = None
    if tipo_personal_id is None:
        errors["tipo_personal"] = "Debe seleccionar un tipo de personal."
    else:
        tipo_personal = personal_repository.obtener_tipo_personal_por_id(tipo_personal_id)
        if not tipo_personal:
            errors["tipo_personal"] = "El tipo de personal seleccionado no existe."
        else:
            cleaned_data["tipo_personal_id"] = tipo_personal.id

    # --- 5. Tipo de menú ---
    if tipo_menu_id is None:
        errors["tipo_menu"] = "Debe seleccionar un tipo de menú."
    else:
        tipo_menu = session.get(TipoMenu, tipo_menu_id)
        if not tipo_menu:
            errors["tipo_menu"] = "El tipo de menú seleccionado no existe."
        else:
            cleaned_data["tipo_menu_id"] = tipo_menu.id

    # --- 6. Sector según tipo de personal ---
    if tipo_personal is not None:
        if _es_residente(tipo_personal):
            # Los residentes nunca tienen sector
            cleaned_data["sector_id"] = None
        elif sector_id is None:
            if _es_fijo(tipo_personal):
                errors["sector"] = "El sector es obligatorio para el Personal Fijo."
            else:
                cleaned_data["sector_id"] = None
        else:
            sector = session.get(Sectores, sector_id)
            if not sector:
                errors["sector"] = "El sector seleccionado no existe."
            elif not sector.activo and (
                not existing_person or existing_person.sector_id != sector.id
            ):
                errors["sector"] = "El sector seleccionado está inactivo y no admite nuevas asignaciones."
            else:
                cleaned_data["sector_id"] = sector.id

    cleaned_data["is_active"] = _parse_bool(payload.get("is_active"), default=True)

    return len(errors) == 0, errors, cleaned_data


# ---------------------------------------------------------------------------
# Permisos del Jefe de Servicio
# ---------------------------------------------------------------------------
def validar_permiso_jefe_servicio_sobre_persona(
    usuario_actual: dict = None,
    persona: Personal = None,
    tipo_personal_id: int = None,
    sector_id_destino: int = None,
):
    """
    Verifica si un Jefe de Servicio tiene permisos sobre un sector, tipo de personal o registro específico.

    Devuelve (es_permitido, mensaje_error, sector_jefe_id).
    """
    if not _es_jefe_servicio(usuario_actual):
        return True, None, None

    sector_jefe_id = _sector_del_usuario(usuario_actual)

    if persona and _es_residente(persona.tipo_personal):
        return False, "Un Jefe de Servicio no puede gestionar personas de tipo Residente.", sector_jefe_id

    if tipo_personal_id:
        tipo_personal = personal_repository.obtener_tipo_personal_por_id(tipo_personal_id)
        if _es_residente(tipo_personal):
            return False, "Un Jefe de Servicio no puede crear ni gestionar personal de tipo Residente.", sector_jefe_id
    
    if not sector_jefe_id:
        return False, "El usuario Jefe de Servicio no tiene un sector asignado.", None

    if persona and persona.sector_id != sector_jefe_id:
        return False, "No tiene permisos para interactuar con personal de otro sector.", sector_jefe_id

    if sector_id_destino is not None and _safe_int(sector_id_destino) != sector_jefe_id:
        return False, f"Solo puede registrar o asignar personal a su propio sector (Sector ID: {sector_jefe_id}).", sector_jefe_id

    return True, None, sector_jefe_id


def resolver_sector_para_busqueda(usuario_actual: dict = None, sector_id_solicitado=None):
    """Determina el ID de sector a filtrar según si el usuario es Jefe de Servicio."""
    if not _es_jefe_servicio(usuario_actual):
        return sector_id_solicitado, False
    return _sector_del_usuario(usuario_actual), True


# ---------------------------------------------------------------------------
# Alta / modificación
# ---------------------------------------------------------------------------
def crear_personal(payload: dict, usuario_actual: dict = None):
    """Crea y guarda un nuevo registro de personal tras validar sus campos y permisos."""
    payload = dict(payload or {})  # copia: no mutamos lo que nos pasan

    tipo_personal_id = _safe_int(payload.get("tipo_personal_id"))
    sector_id = _safe_int(payload.get("sector_id"))

    # 1. Permisos del Jefe de Servicio
    permitido, msj_error, sector_jefe_id = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual,
        tipo_personal_id=tipo_personal_id,
        sector_id_destino=sector_id,
    )
    if not permitido:
        return False, None, {"permisos": msj_error}

    # 2. Un Jefe de Servicio siempre crea personal en SU sector,
    #    aunque no haya mandado sector_id en el payload.
    if sector_jefe_id:
        payload["sector_id"] = sector_jefe_id

    # 3. Validación de campos
    is_valid, errors, cleaned_data = _validate_person_payload(payload, db.session)
    if not is_valid:
        return False, None, errors

    # 4. Crear y guardar
    personal = Personal(
        dni=cleaned_data["dni"],
        nombre=cleaned_data["nombre"],
        apellido=cleaned_data["apellido"],
        tipo_personal_id=cleaned_data["tipo_personal_id"],
        tipo_menu_id=cleaned_data["tipo_menu_id"],
        sector_id=cleaned_data.get("sector_id"),
        activo=cleaned_data["is_active"],
    )
    personal_creado = personal_repository.crear_personal(personal)
    return True, personal_creado, {}


def actualizar_personal(person_id: int, payload: dict, usuario_actual: dict = None):
    """Actualiza la información de un integrante del personal existente."""
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return False, None, {"not_found": "Persona no encontrada"}

    payload = dict(payload or {})  # copia: no mutamos lo que nos pasan

    nuevo_tipo_id = _safe_int(payload.get("tipo_personal_id", persona.tipo_personal_id))
    nuevo_sector_id = _safe_int(payload.get("sector_id", persona.sector_id))

    # 1. Permisos (incluye: no tocar Residentes ni personal de otro sector)
    permitido, msj_error, sector_jefe_id = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual,
        persona=persona,
        tipo_personal_id=nuevo_tipo_id,
        sector_id_destino=nuevo_sector_id,
    )
    if not permitido:
        return False, None, {"permisos": msj_error}

    # Un Jefe de Servicio no puede cambiar el sector de nadie
    if sector_jefe_id:
        nuevo_sector_id = sector_jefe_id

    # 2. Completar campos no enviados con los valores actuales de la persona
    payload_completo = {
        "dni": payload.get("dni", persona.dni),
        "nombre": payload.get("nombre", persona.nombre),
        "apellido": payload.get("apellido", persona.apellido),
        "tipo_personal_id": nuevo_tipo_id,
        "tipo_menu_id": _safe_int(payload.get("tipo_menu_id", persona.tipo_menu_id)),
        "sector_id": nuevo_sector_id,
    }

    is_valid, errors, cleaned_data = _validate_person_payload(
        payload_completo, db.session, existing_person=persona
    )
    if not is_valid:
        return False, None, errors

    persona.dni = cleaned_data["dni"]
    persona.nombre = cleaned_data["nombre"]
    persona.apellido = cleaned_data["apellido"]
    persona.tipo_personal_id = cleaned_data["tipo_personal_id"]
    persona.tipo_menu_id = cleaned_data["tipo_menu_id"]
    persona.sector_id = cleaned_data.get("sector_id")
    # Nota: el estado activo/inactivo NO se cambia acá; para eso están
    # activar_personal() y eliminar_o_desactivar_personal().

    persona_actualizada = personal_repository.actualizar_personal_existente(persona)
    return True, persona_actualizada, {}


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------
def listar_personal(
    pagina_actual: int = 1,
    por_pagina: int = 5,
    dni=None,
    nombre_o_apellido=None,
    sector_id=None,
    tipo_personal_id=None,
    activo=None,
    order_by="apellido_nombre",
    order_dir="asc",
    es_jefe_servicio: bool = False,
    fecha_consulta = None
):
    """Consulta paginada y filtrada del personal."""
    return personal_repository.listar_personal_busqueda(
        pagina_actual=pagina_actual,
        por_pagina=por_pagina,
        dni=dni,
        nombre_o_apellido=nombre_o_apellido,
        sector_id=sector_id,
        tipo_personal_id=tipo_personal_id,
        activo=activo,
        order_by=order_by,
        order_dir=order_dir,
        es_jefe_servicio=es_jefe_servicio,
        fecha_consulta=fecha_consulta
    )


def obtener_personal_por_id(person_id: int, usuario_actual: dict = None):
    """
    Obtiene los datos de una persona por ID verificando los permisos del usuario.

    Devuelve (persona, tipo_error).
    """
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return None, "not_found"

    if not _es_jefe_servicio(usuario_actual):
        return persona, None

    # Si es residente, un Jefe de Servicio siempre lo puede ver (tenga o no sector)
    if _es_residente(persona.tipo_personal):
        return persona, None

    # Si es personal de sector, el Jefe debe tener sector y coincidir
    sector_jefe_id = _sector_del_usuario(usuario_actual)
    if not sector_jefe_id or persona.sector_id != sector_jefe_id:
        return None, "forbidden"

    return persona, None


def listar_personal_por_sector(
    sector_id: int,
    fecha_consulta: date,
    usuario_actual: dict = None,
    pagina_actual: int = 1,
    por_pagina: int = 10,
):
    """
    Obtiene el personal activo de un sector específico de forma paginada.

    Devuelve (exito, tipo_error, resultado).
    """
    sector = db.session.get(Sectores, sector_id)
    if not sector:
        return False, "not_found", f"El sector con ID {sector_id} no existe."

    if _es_jefe_servicio(usuario_actual):
        sector_jefe_id = _sector_del_usuario(usuario_actual)
        if not sector_jefe_id or sector_id != sector_jefe_id:
            return False, "forbidden", "Un Jefe de Servicio solo puede listar el personal perteneciente a su propio sector."

    personal_paginado, total = listar_personal(
        pagina_actual=pagina_actual,
        por_pagina=por_pagina,
        sector_id=sector_id,
        activo=True,
        es_jefe_servicio=False,
        fecha_consulta=fecha_consulta
    )

    return True, None, {
        "sector": sector,
        "personal_paginado": personal_paginado,
        "total": total,
    }


# ---------------------------------------------------------------------------
# Baja / activación
# ---------------------------------------------------------------------------
def eliminar_o_desactivar_personal(person_id: int, usuario_actual: dict = None):
    """Elimina lógicamente (desactiva) si la persona tiene historial o la borra si no posee registros."""
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return False, "not_found", "La persona solicitada no existe."

    permitido, msj_error, _ = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual, persona=persona
    )
    if not permitido:
        return False, "forbidden", msj_error

    if personal_repository.persona_tiene_pedidos_o_entregas(person_id):
        persona.activo = False
        personal_repository.actualizar_personal_existente(persona)
        return True, "desactivado", "La persona tiene registros asociados. Se marcó como inactiva."

    personal_repository.eliminar_personal(persona)
    return True, "eliminado", "La persona fue eliminada correctamente."


def activar_personal(person_id: int, usuario_actual: dict = None):
    """Marca como activo a un integrante del personal previamente desactivado."""
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return False, "not_found", "La persona no existe."

    permitido, msj_error, _ = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual, persona=persona
    )
    if not permitido:
        return False, "forbidden", msj_error

    persona.activo = True
    persona_activada = personal_repository.actualizar_personal_existente(persona)
    return True, "exito", persona_activada


# ---------------------------------------------------------------------------
# Importación CSV
# ---------------------------------------------------------------------------
def _leer_contenido_csv(file_stream) -> str:
    """Lee el contenido de un archivo CSV intentando decodificarlo en UTF-8 o CP1252."""
    contenido = file_stream.read()
    if isinstance(contenido, str):
        return contenido
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenido.decode("cp1252", errors="replace")


def _detectar_delimitador(contenido: str) -> str:
    """Infiere si el separador de columnas del CSV es punto y coma (;) o coma (,)."""
    lineas = contenido.splitlines()
    primera = lineas[0] if lineas else ""
    return ";" if primera.count(";") > primera.count(",") else ","


def importar_personal_csv(file_stream):
    """Procesa un archivo CSV e importa masivamente registros de personal validando duplicados y relaciones."""
    reporte = {
        "procesados": 0,
        "importados": 0,
        "rechazados_cant": 0,
        "errores_detalle": [],
    }

    def rechazar(fila_nro, dni, mensaje):
        reporte["rechazados_cant"] += 1
        reporte["errores_detalle"].append({"fila": fila_nro, "dni": dni, "error": mensaje})

    mapa_sectores = {s.nombre.strip().lower(): s.id for s in db.session.query(Sectores).all()}
    mapa_tipos_personal = {tp.nombre.strip().lower(): tp.id for tp in db.session.query(TipoPersonal).all()}
    mapa_tipos_menu = {tm.nombre.strip().lower(): tm.id for tm in db.session.query(TipoMenu).all()}

    # Una sola consulta con todos los DNIs existentes; se va completando con
    # los que se aceptan del archivo para detectar duplicados dentro del CSV.
    dnis_conocidos = {str(d).strip() for (d,) in db.session.query(Personal.dni).all()}

    contenido = _leer_contenido_csv(file_stream)
    reader = csv.DictReader(io.StringIO(contenido), delimiter=_detectar_delimitador(contenido))

    nuevas_personas = []

    for i, fila_cruda in enumerate(reader, start=2):
        reporte["procesados"] += 1

        # Normalizar encabezados (espacios/mayúsculas) y valores None
        fila = {(k or "").strip().lower(): v for k, v in fila_cruda.items()}

        dni = _clean_str(fila.get("dni"))
        nombre = _clean_str(fila.get("nombre"))
        apellido = _clean_str(fila.get("apellido"))
        txt_tipo_personal = _clean_str(fila.get("tipo_personal"))
        txt_sector = _clean_str(fila.get("sector"))
        txt_tipo_menu = _clean_str(fila.get("tipo_menu"))

        tipo_personal_id = mapa_tipos_personal.get(txt_tipo_personal.lower())
        sector_id = mapa_sectores.get(txt_sector.lower()) if txt_sector else None
        tipo_menu_id = mapa_tipos_menu.get(txt_tipo_menu.lower()) if txt_tipo_menu else None

        if txt_tipo_personal and not tipo_personal_id:
            rechazar(i, dni, f"El tipo de personal '{txt_tipo_personal}' no existe en el sistema.")
            continue

        if txt_sector and not sector_id:
            rechazar(i, dni, f"El sector '{txt_sector}' no existe en el sistema.")
            continue

        if txt_tipo_menu and not tipo_menu_id:
            rechazar(i, dni, f"El tipo de menú '{txt_tipo_menu}' no existe en el sistema.")
            continue

        payload = {
            "dni": dni,
            "nombre": nombre,
            "apellido": apellido,
            "tipo_personal_id": tipo_personal_id,
            "sector_id": sector_id,
            "tipo_menu_id": tipo_menu_id,
            "is_active": True,
        }

        es_valido, errores_dict, cleaned_data = _validate_person_payload(
            payload, db.session, dnis_conocidos=dnis_conocidos
        )
        if not es_valido:
            rechazar(i, dni, " | ".join(f"{campo}: {msj}" for campo, msj in errores_dict.items()))
            continue

        dnis_conocidos.add(cleaned_data["dni"])
        nuevas_personas.append(
            Personal(
                dni=cleaned_data["dni"],
                nombre=cleaned_data["nombre"],
                apellido=cleaned_data["apellido"],
                tipo_personal_id=cleaned_data["tipo_personal_id"],
                sector_id=cleaned_data.get("sector_id"),
                tipo_menu_id=cleaned_data["tipo_menu_id"],
                activo=cleaned_data["is_active"],
            )
        )
        reporte["importados"] += 1

    if nuevas_personas:
        try:
            personal_repository.guardar_varios_personal(nuevas_personas)
        except Exception:
            db.session.rollback()
            reporte["importados"] = 0
            reporte["rechazados_cant"] = reporte["procesados"]
            reporte["errores_detalle"].append({
                "fila": 0,
                "dni": "-",
                "error": "Error al guardar en la base de datos. No se importó ninguna fila.",
            })

    return reporte