from src.core.database import db
import io
import csv
from src.core.models.personal import Personal
from sqlalchemy import or_, asc, desc
from sqlalchemy.orm import joinedload
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.tipo_menu import TipoMenu
from src.core.models.sectores import Sectores
from src.core.Repository.personal.validators import validate_person_payload
from src.core.models.ajuste import Ajustes

def crear_personal(payload):
    session = db.session

    is_valid, errors, cleaned_data = validate_person_payload(payload,session)
    if not is_valid:
        return False, None, errors

    personal = Personal(
        dni=cleaned_data["dni"],
        nombre=cleaned_data["firstname"],
        apellido=cleaned_data["lastname"],
        tipo_personal_id=cleaned_data["staff_type_id"],
        tipo_menu_id=cleaned_data["menu_type_id"],
        sector_id=cleaned_data.get("sector_id"),
        activo=cleaned_data.get("is_active", True)
    )

    session.add(personal)
    session.commit()

    return True, personal, {}

def obtener_items_por_pagina() -> int:
    """Obtiene la cantidad de ítems por página desde la configuración global (Ajustes)."""
    ajuste = db.session.query(Ajustes).first()
    if ajuste and ajuste.items_por_pagina:
        # Aseguramos el máximo de 25 especificado
        return min(ajuste.items_por_pagina, 25)
    return 25  # Valor por defecto si la tabla no tiene registros

def listar_personal(
    page=1,
    per_page=None,
    dni=None,
    nombre_o_apellido=None,
    sector_id=None,
    tipo_personal_id=None,
    activo=None,
    order_by="apellido_nombre",
    order_dir="asc",
):
    """
    Lista el personal aplicando filtros, ordenamiento y límites de Ajustes sin usar clase Pagination.
    """
    session = db.session
    query = session.query(Personal).options(
        joinedload(Personal.tipo_personal),
        joinedload(Personal.sector),
        joinedload(Personal.tipo_menu),
    )

    # --- 1. Filtros ---
    if dni:
        query = query.filter(Personal.dni.ilike(f"%{dni.strip()}%"))

    if nombre_o_apellido:
        termino = f"%{nombre_o_apellido.strip()}%"
        query = query.filter(
            or_(
                Personal.nombre.ilike(termino),
                Personal.apellido.ilike(termino)
            )
        )

    if sector_id:
        query = query.filter(Personal.sector_id == sector_id)

    if tipo_personal_id:
        query = query.filter(Personal.tipo_personal_id == tipo_personal_id)

    if activo is not None:
        query = query.filter(Personal.activo == activo)

    # --- 2. Total para el cálculo de páginas ---
    total = query.count()

    # --- 3. Ordenamiento ---
    direccion = asc if order_dir == "asc" else desc

    if order_by == "dni":
        query = query.order_by(direccion(Personal.dni))
    elif order_by == "created_at":
        query = query.order_by(direccion(Personal.created_at))
    else:  # Por defecto: Apellido y Nombre
        if order_dir == "asc":
            query = query.order_by(asc(Personal.apellido), asc(Personal.nombre))
        else:
            query = query.order_by(desc(Personal.apellido), desc(Personal.nombre))

    # --- 4. Aplicar offset y limit ---
    if per_page is None:
        per_page = obtener_items_por_pagina()
    else:
        per_page = max(min(per_page, 25), 1)

    page = max(page, 1)
    items = query.limit(per_page).offset((page - 1) * per_page).all()

    # Devuelve una tupla o diccionario simple con los resultados y metadatos
    return items, total, page, per_page


def actualizar_personal(person_id: int, payload: dict):
    """
    Valida el payload y actualiza la información de una persona existente.
    Devuelve: (éxito: bool, persona: Personal | None, errores: dict)
    """
    session = db.session
    persona = session.query(Personal).get(person_id)

    if not persona:
        return False, None, {"general": "La persona especificada no existe."}

    # Validar el payload pasando la instancia existente para no rebotar su propio DNI
    is_valid, errors, cleaned_data = validate_person_payload(
        payload, session, existing_person=persona
    )

    if not is_valid:
        return False, None, errors

    # Actualizar los campos en el objeto
    persona.dni = cleaned_data["dni"]
    persona.nombre = cleaned_data["firstname"]
    persona.apellido = cleaned_data["lastname"]
    persona.tipo_personal_id = cleaned_data["staff_type_id"]
    persona.tipo_menu_id = cleaned_data["menu_type_id"]
    persona.sector_id = cleaned_data.get("sector_id")
    persona.activo = cleaned_data.get("is_active", True)

    session.commit()

    return True, persona, {}

def obtener_personal_por_id(person_id: int):
    return db.session.query(Personal).get(person_id)

def persona_tiene_pedidos_o_entregas(persona: Personal) -> bool:
    """
    Verifica si la persona tiene pedidos o entregas asociadas.
    (Ajustar según las relaciones reales cuando tengan los modelos de Pedidos/Entregas).
    """
    # Si tienen definida la relación en el modelo Personal (ej. persona.pedidos):
    # return len(persona.pedidos) > 0 or len(persona.entregas) > 0
    
    # Por ahora, si no hay modelos de pedidos vinculados, devuelve False.
    has_pedidos = getattr(persona, "pedidos", [])
    has_entregas = getattr(persona, "entregas", [])
    return bool(has_pedidos or has_entregas)


def eliminar_o_desactivar_personal(person_id: int):
    """
    Intenta eliminar la persona. Si tiene pedidos/entregas asociados,
    la marca como inactiva respetando la regla de negocio.
    Devuelve: (éxito: bool, accion: str, mensaje: str)
    """
    session = db.session
    persona = session.query(Personal).get(person_id)

    if not persona:
        return False, "error", "La persona no existe."

    if persona_tiene_pedidos_o_entregas(persona):
        # Regla de negocio: No se elimina, se desactiva
        persona.activo = False
        session.commit()
        return True, "desactivado", "La persona tiene registros asociados. Se marcó como inactiva."

    # Si no tiene registros históricos, se elimina físicamente
    session.delete(persona)
    session.commit()
    return True, "eliminado", "La persona fue eliminada correctamente."


def desactivar_personal(person_id: int):
    """Desactiva explícitamente a una persona (activo = False)."""
    session = db.session
    persona = session.query(Personal).get(person_id)

    if not persona:
        return False, "La persona no existe."

    persona.activo = False
    session.commit()
    return True, persona


def activar_personal(person_id: int):
    """Activa nuevamente a una persona (activo = True)."""
    session = db.session
    persona = session.query(Personal).get(person_id)

    if not persona:
        return False, "La persona no existe."

    persona.activo = True
    session.commit()
    return True, persona

def importar_personal_csv(archivo_csv_stream):
    """
    Lee un archivo CSV de personal, valida cada fila con las reglas de negocio
    y retorna un resumen con procesados, importados y rechazados con sus motivos.
    """
    session = db.session
    
    # 1. Cargar diccionarios auxiliares para mapear nombres de texto en el CSV a sus IDs en BD
    tipos_personal = {tp.nombre.strip().lower(): tp.id for tp in session.query(TipoPersonal).all()}
    tipos_menu = {tm.nombre.strip().lower(): tm.id for tm in session.query(TipoMenu).all()}
    sectores = {sec.nombre.strip().lower(): sec.id for sec in session.query(Sectores).all()}

    # 2. Leer el stream del archivo subido (asumiendo formato UTF-8)
    if isinstance(archivo_csv_stream, bytes):
        archivo_text = io.StringIO(archivo_csv_stream.decode("utf-8-sig"))
    elif isinstance(archivo_csv_stream, str):
        archivo_text = io.StringIO(archivo_csv_stream)
    else:
        archivo_text = io.TextIOWrapper(archivo_csv_stream, encoding="utf-8-sig")

    reader = csv.DictReader(archivo_text)

    registros_procesados = 0
    registros_importados = 0
    registros_rechazados = []

    # 3. Procesar fila por fila
    for numero_fila, fila in enumerate(reader, start=2):  # start=2 considerando el encabezado en la fila 1
        registros_procesados += 1

        # Extraer campos limpios del CSV
        dni = fila.get("dni", "").strip()
        nombre = fila.get("nombre", "").strip()
        apellido = fila.get("apellido", "").strip()
        str_tipo_personal = fila.get("tipo_personal", "").strip().lower()
        str_sector = fila.get("sector", "").strip().lower()
        str_tipo_menu = fila.get("tipo_menu", "").strip().lower()

        # Resolver IDs a partir de los nombres ingresados en el CSV
        staff_type_id = tipos_personal.get(str_tipo_personal)
        menu_type_id = tipos_menu.get(str_tipo_menu)
        sector_id = sectores.get(str_sector) if str_sector else None

        payload = {
            "dni": dni,
            "firstname": nombre,
            "lastname": apellido,
            "staff_type_id": staff_type_id,
            "menu_type_id": menu_type_id,
            "sector_id": sector_id,
            "is_active": True
        }

        # Aplicar el validador del dominio
        is_valid, errors, cleaned_data = validate_person_payload(payload, session)

        # Validaciones de resolución de nombres adicionales si no se encontraron en BD
        if not staff_type_id and str_tipo_personal:
            errors["tipo_personal"] = f"El tipo de personal '{fila.get('tipo_personal')}' no existe en la base de datos."
        if not menu_type_id and str_tipo_menu:
            errors["tipo_menu"] = f"El tipo de menú '{fila.get('tipo_menu')}' no existe en la base de datos."
        if str_sector and not sector_id:
            errors["sector"] = f"El sector '{fila.get('sector')}' no existe en la base de datos."

        if errors:
            registros_rechazados.append({
                "fila": numero_fila,
                "dni": dni,
                "nombre_completo": f"{apellido}, {nombre}",
                "errores": list(errors.values())
            })
            continue

        # Crear y persistir el objeto Personal
        persona = Personal(
            dni=cleaned_data["dni"],
            nombre=cleaned_data["firstname"],
            apellido=cleaned_data["lastname"],
            tipo_personal_id=cleaned_data["staff_type_id"],
            tipo_menu_id=cleaned_data["menu_type_id"],
            sector_id=cleaned_data.get("sector_id"),
            activo=True
        )
        session.add(persona)
        registros_importados += 1

    # Si hubo al menos un alta exitosa, confirmamos la transacción
    if registros_importados > 0:
        session.commit()

    return {
        "procesados": registros_procesados,
        "importados": registros_importados,
        "rechazados_cant": len(registros_rechazados),
        "errores_detalle": registros_rechazados
    }
