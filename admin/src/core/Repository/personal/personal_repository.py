from src.core.database import db
from src.core.models.personal import Personal
from sqlalchemy import or_, asc, desc
from sqlalchemy.orm import joinedload
from src.core.models.tipo_personal import TipoPersonal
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
        query = query.filter(Personal.activo.is_(activo))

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
def obtener_personal_por_dni(dni: str) -> Personal | None:
    return db.session.query(Personal).filter_by(dni=dni).first()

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

