import io
import csv
import re
from src.core.database import db
from src.core.models.personal import Personal
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.tipo_menu import TipoMenu
from src.core.models.sectores import Sectores
from src.core.models.ajuste import Ajustes
from src.core.Repository import personal_repository
from src.core.Repository.usuarios_repository import obtener_usuario_por_id


def _validate_person_payload(payload: dict, session, existing_person: Personal = None):
    """
    Función privada para validar el payload de creación/edición de personal.
    Devuelve: (is_valid: bool, errors: dict, cleaned_data: dict)
    """
    errors = {}
    cleaned_data = {}

    if not isinstance(payload, dict):
        payload = {}

    # --- 1. Extraer campos de forma segura ---
    raw_dni = payload.get("dni")
    raw_nombre = payload.get("nombre") or payload.get("firstname")
    raw_apellido = payload.get("apellido") or payload.get("lastname")
    
    dni = str(raw_dni).strip() if raw_dni is not None else ""
    firstname = str(raw_nombre).strip() if raw_nombre is not None else ""
    lastname = str(raw_apellido).strip() if raw_apellido is not None else ""

    raw_staff_type_id = payload.get("staff_type_id") or payload.get("tipo_personal_id")
    raw_menu_type_id = payload.get("menu_type_id") or payload.get("tipo_menu_id")
    raw_sector_id = payload.get("sector_id")
    is_active = payload.get("is_active", True)

    def safe_int(val):
        try:
            return int(val) if val is not None and str(val).strip() != "" else None
        except (ValueError, TypeError):
            return None

    staff_type_id = safe_int(raw_staff_type_id)
    menu_type_id = safe_int(raw_menu_type_id)
    sector_id = safe_int(raw_sector_id)

    # --- 2. Validar DNI ---
    if not dni:
        errors["DNI"] = "El DNI es un campo obligatorio."
    elif not re.match(r"^\d{7,8}$", dni):
        errors["DNI"] = "El DNI debe contener entre 7 y 8 dígitos numéricos."
    else:
        persona_existente = personal_repository.obtener_personal_por_dni(dni)
        if persona_existente and (not existing_person or persona_existente.id != existing_person.id):
            errors["dni_existente"] = "Ya existe una persona registrada con ese DNI."
        else:
            cleaned_data["dni"] = dni

    # --- 3. Validar Nombre y Apellido ---
    if not firstname:
        errors["Nombre"] = "El nombre es un campo obligatorio."
    else:
        cleaned_data["firstname"] = firstname

    if not lastname:
        errors["Apellido"] = "El apellido es un campo obligatorio."
    else:
        cleaned_data["lastname"] = lastname

    # --- 4. Validar Tipo de Personal ---
    staff_type = None
    if staff_type_id is None:
        errors["Tipo"] = "Debe seleccionar un tipo de personal."
    else:
        staff_type = personal_repository.obtener_tipo_personal_por_id(staff_type_id)
        if not staff_type:
            errors["Tipo"] = "El tipo de personal seleccionado no existe."
        else:
            cleaned_data["staff_type_id"] = staff_type.id

    # --- 5. Validar Tipo de Menú ---
    if menu_type_id is None:
        errors["Menu"] = "Debe seleccionar un tipo de menú."
    else:
        menu_type = session.get(TipoMenu, menu_type_id)
        if not menu_type:
            errors["Menu"] = "El tipo de menú seleccionado no existe."
        else:
            cleaned_data["menu_type_id"] = menu_type.id

    # --- 6. Validar Sector según Tipo de Personal ---
    if staff_type is not None:
        is_fixed_staff = staff_type.nombre.lower() in ["personal fijo", "fijo"]
        is_resident = staff_type.nombre.lower() in ["residente", "residentes"]

        if is_fixed_staff:
            if sector_id is None:
                errors["Sector"] = "El sector es obligatorio para el Personal Fijo."
            else:
                sector = session.get(Sectores, sector_id)
                if not sector:
                    errors["Sector"] = "El sector seleccionado no existe."
                else:
                    cleaned_data["sector_id"] = sector.id

        elif is_resident:
            cleaned_data["sector_id"] = None

        else:
            if sector_id is not None:
                sector = session.get(Sectores, sector_id)
                if not sector:
                    errors["Sector"] = "El sector seleccionado no existe."
                else:
                    cleaned_data["sector_id"] = sector.id
            else:
                cleaned_data["sector_id"] = None

    cleaned_data["is_active"] = bool(is_active)

    is_valid = len(errors) == 0
    return is_valid, errors, cleaned_data


def validar_permiso_jefe_servicio_sobre_persona(
    usuario_actual: dict = None, 
    persona: Personal = None, 
    tipo_personal_id: int = None, 
    sector_id_destino: int = None
):
    """
    Valida si el usuario logueado (si es Jefe de Servicio) tiene derecho a realizar 
    operaciones de lectura/escritura/eliminación sobre una persona dada o sector/tipo destino.
    
    Si usuario_actual es None (ej: invocación desde controlador HTML/web), no aplica restricciones.
    Retorna: (es_permitido: bool, error_msg: str, sector_jefe_id: int | None)
    """
    if not usuario_actual:
        return True, None, None

    rol = usuario_actual.get("rol")
    if rol != "Jefe de Servicio":
        return True, None, None

    # Obtener el sector asignado al Jefe de Servicio
    user_id = usuario_actual.get("user_id")
    usuario_db = obtener_usuario_por_id(user_id) if user_id else None
    sector_jefe_id = usuario_db.sector_id if usuario_db else None

    if not sector_jefe_id:
        return False, "El usuario Jefe de Servicio no tiene un sector asignado.", None

    # 1. Validar Tipo de Personal (Un Jefe de Servicio no puede gestionar ni crear Residentes)
    if tipo_personal_id:
        tipo_personal = personal_repository.obtener_tipo_personal_por_id(tipo_personal_id)
        if tipo_personal and tipo_personal.nombre.lower() in ["residente", "residentes"]:
            return False, "Un Jefe de Servicio no puede crear ni gestionar personal de tipo Residente.", sector_jefe_id

    # 2. Validar persona existente (para Editar / Eliminar / Ver detalle)
    if persona:
        if persona.sector_id != sector_jefe_id:
            return False, "No tiene permisos para interactuar con personal de otro sector.", sector_jefe_id

    # 3. Validar sector asignado (Crear / Cambiar de sector)
    if sector_id_destino is not None and int(sector_id_destino) != sector_jefe_id:
        return False, f"Solo puede registrar o asignar personal a su propio sector (Sector ID: {sector_jefe_id}).", sector_jefe_id

    return True, None, sector_jefe_id


def resolver_sector_para_busqueda(usuario_actual: dict = None, sector_id_solicitado=None):
    """
    Resuelve el sector_id y la bandera es_jefe_servicio para las búsquedas/listados.
    """
    if not usuario_actual or usuario_actual.get("rol") != "Jefe de Servicio":
        return sector_id_solicitado, False

    user_id = usuario_actual.get("user_id")
    usuario_db = obtener_usuario_por_id(user_id) if user_id else None
    sector_jefe_id = usuario_db.sector_id if usuario_db else None

    return sector_jefe_id, True


def crear_personal(payload: dict, usuario_actual: dict = None):
    raw_staff_type_id = payload.get("staff_type_id") or payload.get("tipo_personal_id")
    raw_sector_id = payload.get("sector_id")

    def safe_int(val):
        try:
            return int(val) if val is not None and str(val).strip() != "" else None
        except (ValueError, TypeError):
            return None

    tipo_personal_id = safe_int(raw_staff_type_id)
    sector_id = safe_int(raw_sector_id)

    # 1. Validar Permisos del Jefe de Servicio
    permitido, msj_error, sector_jefe_id = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual,
        tipo_personal_id=tipo_personal_id,
        sector_id_destino=sector_id
    )
    if not permitido:
        return False, None, {"permisos": msj_error}

    # 2. Si es Jefe de Servicio:
    # Si especificó un sector en el payload, forzamos que sea el suyo.
    # Si NO envió el sector, NO se lo asignamos automáticamente para que `_validate_person_payload`
    # detecte que falta el campo obligatorio y devuelva un error 400.
    if sector_jefe_id and sector_id is not None:
        payload["sector_id"] = sector_jefe_id

    # 3. Validación técnica de campos del payload
    is_valid, errors, cleaned_data = _validate_person_payload(payload, db.session)
    if not is_valid:
        return False, None, errors

    # 4. Crear entidad y guardar en BD
    personal = Personal(
        dni=cleaned_data["dni"],
        nombre=cleaned_data["firstname"],
        apellido=cleaned_data["lastname"],
        tipo_personal_id=cleaned_data["staff_type_id"],
        tipo_menu_id=cleaned_data["menu_type_id"],
        sector_id=cleaned_data.get("sector_id"),
        activo=cleaned_data.get("is_active", True)
    )

    personal_creado = personal_repository.crear_personal(personal)
    return True, personal_creado, {}


def actualizar_personal(person_id: int, payload: dict, usuario_actual: dict = None):
    persona = personal_repository.obtener_personal_por_id(person_id)

    if not persona:
        return False, None, {"not_found": "Persona no encontrada"}

    raw_staff_type_id = payload.get("staff_type_id") or payload.get("tipo_personal_id", persona.tipo_personal_id)
    raw_sector_id = payload.get("sector_id", persona.sector_id)

    def safe_int(val):
        try:
            return int(val) if val is not None and str(val).strip() != "" else None
        except (ValueError, TypeError):
            return None

    nuevo_tipo_id = safe_int(raw_staff_type_id)
    nuevo_sector_id = safe_int(raw_sector_id)

    # 1. Validar Permisos sobre la persona actual (No modificar Residentes ni personal de otro sector)
    if persona.tipo_personal and persona.tipo_personal.nombre.lower() in ["residente", "residentes"]:
        # Verificar si quien edita es Jefe de Servicio
        if usuario_actual and usuario_actual.get("rol") == "Jefe de Servicio":
            return False, None, {"permisos": "Un Jefe de Servicio no puede modificar personas de tipo Residente."}

    permitido, msj_error, sector_jefe_id = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual,
        persona=persona,
        tipo_personal_id=nuevo_tipo_id,
        sector_id_destino=nuevo_sector_id
    )
    if not permitido:
        return False, None, {"permisos": msj_error}

    # Si es Jefe de Servicio, se fuerza siempre su propio sector (imposibilita cambiar el sector a un personal)
    if sector_jefe_id:
        payload["sector_id"] = sector_jefe_id

    # Completar los campos no provistos con los valores existentes de la persona
    payload_completo = {
        "dni": payload.get("dni", persona.dni),
        "firstname": payload.get("nombre") or payload.get("firstname", persona.nombre),
        "lastname": payload.get("apellido") or payload.get("lastname", persona.apellido),
        "staff_type_id": nuevo_tipo_id,
        "menu_type_id": safe_int(payload.get("menu_type_id") or payload.get("tipo_menu_id", persona.tipo_menu_id)),
        "sector_id": payload.get("sector_id", persona.sector_id),
        "is_active": payload.get("activo", payload.get("is_active", persona.activo))
    }

    is_valid, errors, cleaned_data = _validate_person_payload(payload_completo, db.session, existing_person=persona)
    if not is_valid:
        return False, None, errors

    persona.dni = cleaned_data["dni"]
    persona.nombre = cleaned_data["firstname"]
    persona.apellido = cleaned_data["lastname"]
    persona.tipo_personal_id = cleaned_data["staff_type_id"]
    persona.tipo_menu_id = cleaned_data["menu_type_id"]
    persona.sector_id = cleaned_data.get("sector_id")
    persona.activo = cleaned_data.get("is_active", True)

    persona_actualizada = personal_repository.actualizar_personal_existente(persona)
    return True, persona_actualizada, {}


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
):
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
        es_jefe_servicio=es_jefe_servicio
    )


def obtener_items_por_pagina() -> int:
    ajuste = db.session.query(Ajustes).first()
    if ajuste and ajuste.items_por_pagina:
        return min(ajuste.items_por_pagina, 25)
    return 25


def obtener_personal_por_id(person_id: int, usuario_actual: dict = None):
    """
    Obtiene la persona por ID.
    Si se pasa usuario_actual y su rol es 'Jefe de Servicio', valida
    que pertenezca a su sector o que sea de tipo Residente.
    """
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return None, "not_found"

    # Si no se envía usuario_actual o no es Jefe de Servicio, se devuelve la persona sin restricciones
    if not usuario_actual or usuario_actual.get("rol") != "Jefe de Servicio":
        return persona, None

    # Validar permisos para Jefe de Servicio
    user_id = usuario_actual.get("user_id")
    usuario_db = obtener_usuario_por_id(user_id) if user_id else None
    sector_usuario_id = usuario_db.sector_id if usuario_db else None

    es_de_su_sector = (persona.sector_id == sector_usuario_id)
    es_residente = (persona.tipo_personal and persona.tipo_personal.nombre.lower() in ["residente", "residentes"])

    if not (es_de_su_sector or es_residente):
        return None, "forbidden"

    return persona, None


def eliminar_o_desactivar_personal(person_id: int, usuario_actual: dict = None):
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return False, "not_found", "La persona solicitada no existe."

    # 1. Validar si la persona a eliminar es de tipo Residente (Jefe de Servicio no puede eliminar Residentes)
    if persona.tipo_personal and persona.tipo_personal.nombre.lower() in ["residente", "residentes"]:
        if usuario_actual and usuario_actual.get("rol") == "Jefe de Servicio":
            return False, "forbidden", "Un Jefe de Servicio no puede eliminar personas de tipo Residente."

    # 2. Validar permisos generales del Jefe de Servicio sobre la persona (mismo sector)
    permitido, msj_error, _ = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual,
        persona=persona
    )
    if not permitido:
        return False, "forbidden", msj_error

    # 3. Eliminar o desactivar según si posee registros/pedidos asociados
    if personal_repository.persona_tiene_pedidos_o_entregas(person_id):
        persona.activo = False
        personal_repository.actualizar_personal_existente(persona)
        return True, "desactivado", "La persona tiene registros asociados. Se marcó como inactiva."

    personal_repository.eliminar_personal(persona)
    return True, "eliminado", "La persona fue eliminada correctamente."


def activar_personal(person_id: int, usuario_actual: dict = None):
    persona = personal_repository.obtener_personal_por_id(person_id)
    if not persona:
        return False, "not_found", "La persona no existe."

    permitido, msj_error, _ = validar_permiso_jefe_servicio_sobre_persona(
        usuario_actual=usuario_actual, 
        persona=persona
    )
    if not permitido:
        return False, "forbidden", msj_error

    persona.activo = True
    persona_activada = personal_repository.actualizar_personal_existente(persona)
    return True, "exito", persona_activada


def importar_personal_csv(file_stream):
    reporte = {
        "procesados": 0,
        "importados": 0,
        "rechazados_cant": 0,
        "errores_detalle": []
    }

    mapa_sectores = {s.nombre.strip().lower(): s.id for s in db.session.query(Sectores).all()}
    mapa_tipos_personal = {tp.nombre.strip().lower(): tp.id for tp in db.session.query(TipoPersonal).all()}
    mapa_tipos_menu = {tm.nombre.strip().lower(): tm.id for tm in db.session.query(TipoMenu).all()}

    stream = io.TextIOWrapper(file_stream, encoding='utf-8-sig')
    reader = csv.DictReader(stream)

    nuevas_personas = []

    for i, fila in enumerate(reader, start=2):
        reporte["procesados"] += 1

        dni = fila.get("dni", "").strip()
        nombre = fila.get("nombre", "").strip()
        apellido = fila.get("apellido", "").strip()
        
        nombre_tipo_personal = fila.get("tipo_personal", "").strip().lower()
        nombre_sector = fila.get("sector", "").strip().lower()
        nombre_tipo_menu = fila.get("tipo_menu", "").strip().lower()

        tipo_personal_id = mapa_tipos_personal.get(nombre_tipo_personal)
        sector_id = mapa_sectores.get(nombre_sector) if nombre_sector else None
        tipo_menu_id = mapa_tipos_menu.get(nombre_tipo_menu) if nombre_tipo_menu else None

        if nombre_sector and not sector_id:
            reporte["rechazados_cant"] += 1
            reporte["errores_detalle"].append({
                "fila": i,
                "dni": dni,
                "error": f"El sector '{fila.get('sector')}' no existe en el sistema."
            })
            continue

        if nombre_tipo_menu and not tipo_menu_id:
            reporte["rechazados_cant"] += 1
            reporte["errores_detalle"].append({
                "fila": i,
                "dni": dni,
                "error": f"El tipo de menú '{fila.get('tipo_menu')}' no existe en el sistema."
            })
            continue

        payload = {
            "dni": dni,
            "firstname": nombre,
            "lastname": apellido,
            "staff_type_id": tipo_personal_id,
            "sector_id": sector_id,
            "menu_type_id": tipo_menu_id,
            "is_active": True
        }

        es_valido, errores_dict, cleaned_data = _validate_person_payload(payload, db.session)

        if not es_valido:
            mensaje_error = " | ".join(f"{campo}: {msj}" for campo, msj in errores_dict.items())
            reporte["rechazados_cant"] += 1
            reporte["errores_detalle"].append({
                "fila": i,
                "dni": dni,
                "error": mensaje_error
            })
            continue

        nueva_persona = Personal(
            dni=cleaned_data["dni"],
            nombre=cleaned_data["firstname"],
            apellido=cleaned_data["lastname"],
            tipo_personal_id=cleaned_data["staff_type_id"],
            sector_id=cleaned_data.get("sector_id"),
            tipo_menu_id=cleaned_data["menu_type_id"],
            activo=cleaned_data["is_active"]
        )
        nuevas_personas.append(nueva_persona)
        reporte["importados"] += 1

    if nuevas_personas:
        try:
            personal_repository.guardar_varios_personal(nuevas_personas)
        except Exception as e:
            reporte["importados"] = 0
            reporte["rechazados_cant"] = reporte["procesados"]
            reporte["errores_detalle"].append({
                "fila": 0,
                "dni": "-",
                "error": f"Error al guardar en la base de datos: {str(e)}"
            })

    return reporte

def listar_personal_por_sector(
    sector_id: int, 
    usuario_actual: dict = None, 
    pagina_actual: int = 1, 
    por_pagina: int = 10
):
    """
    Obtiene el personal activo de un sector específico.
    Valida la existencia del sector y los permisos si el usuario es Jefe de Servicio.
    
    Retorna: (exito: bool, tipo_error: str | None, resultado: dict | str)
    """
    # 1. Verificar existencia del sector
    sector = db.session.get(Sectores, sector_id)
    if not sector:
        return False, "not_found", f"El sector con ID {sector_id} no existe."

    # 2. Control de permisos para Jefe de Servicio
    if usuario_actual and usuario_actual.get("rol") == "Jefe de Servicio":
        user_id = usuario_actual.get("user_id")
        usuario_db = obtener_usuario_por_id(user_id) if user_id else None
        sector_usuario_id = usuario_db.sector_id if usuario_db else None

        if sector_id != sector_usuario_id:
            return False, "forbidden", "Un Jefe de Servicio solo puede listar el personal perteneciente a su propio sector."

    # 3. Consulta al repositorio (Personal activo del sector)
    personal_paginado, total = listar_personal(
        pagina_actual=pagina_actual,
        por_pagina=por_pagina,
        sector_id=sector_id,
        activo=True,
        es_jefe_servicio=False  # No incluye residentes sin sector asignado en este listado puntual por sector
    )

    return True, None, {
        "sector": sector,
        "personal_paginado": personal_paginado,
        "total": total
    }