import re

from src.core.database import db
import io
import csv
from src.core.models.personal import Personal
from sqlalchemy import or_, asc, desc
from sqlalchemy.orm import joinedload
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.tipo_menu import TipoMenu
from src.core.models.sectores import Sectores
from src.core.Repository.validators import validate_person_payload
from src.core.models.ajuste import Ajustes
from src.core.models.detalle_pedido import DetallePedido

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

def crear_personal_seed(personal: Personal) -> Personal:
    db.session.add(personal)
    db.session.commit()
    return personal

def obtener_items_por_pagina() -> int:
    """Obtiene la cantidad de ítems por página desde la configuración global (Ajustes)."""
    ajuste = db.session.query(Ajustes).first()
    if ajuste and ajuste.items_por_pagina:
        return min(ajuste.items_por_pagina, 25)
    return 25  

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
    es_jefe_servicio: bool = False,  # <--- Nuevo parámetro
):
    """
    Lista el personal aplicando filtros, ordenamiento y paginación.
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

    # Lógica de Sector / Jefe de Servicio:
    if es_jefe_servicio and sector_id:
        # Se realiza un JOIN implícito o explícito para buscar el nombre 'Residente'
        query = query.outerjoin(Personal.tipo_personal).filter(
            or_(
                Personal.sector_id == sector_id,
                TipoPersonal.nombre == 'Residente'
            )
        )
    elif sector_id:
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
    elif order_by == "fecha_creacion":
        query = query.order_by(direccion(Personal.created_at))
    else:  # Por defecto: Apellido y Nombre
        if order_dir == "asc":
            query = query.order_by(asc(Personal.apellido), asc(Personal.nombre))
        else:
            query = query.order_by(desc(Personal.apellido), desc(Personal.nombre))

    # --- 4. Paginación ---
    offset_calculado = (pagina_actual - 1) * por_pagina
    items = query.limit(por_pagina).offset(offset_calculado).all()

    return items, total

def obtener_tipo_personal_por_id(tipo_id):
    """Retorna la entidad TipoPersonal o None si no existe."""
    return db.session.get(TipoPersonal, tipo_id)

def actualizar_personal(person_id: int, payload: dict):
    """
    Valida el payload y actualiza la información de una persona existente.
    Devuelve: (éxito: bool, persona: Personal | None, errores: dict)
    """
    session = db.session
    persona = session.get(Personal, person_id)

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
    return db.session.query(Personal).options(
        joinedload(Personal.tipo_personal),
        joinedload(Personal.sector),
        joinedload(Personal.tipo_menu)
    ).filter(Personal.id == person_id).first()
def obtener_personal_por_dni(dni: str):
    """Busca una persona por su número de DNI."""
    return db.session.query(Personal).filter(Personal.dni == str(dni).strip()).first()

def persona_tiene_pedidos_o_entregas(person_id: int) -> bool:
    return db.session.query(
        db.session.query(DetallePedido).filter(DetallePedido.persona_id == person_id).exists()
    ).scalar()

def eliminar_o_desactivar_personal(person_id: int):
    """
    Intenta eliminar la persona. Si tiene pedidos/entregas asociados,
    la marca como inactiva.
    Devuelve: (éxito: bool, accion: str, mensaje: str)
    """
    session = db.session
    persona = session.query(Personal).get(person_id)

    if not persona:
        # Retornamos 'not_found' como accion para identificar el 404
        return False, "not_found", "La persona solicitada no existe."

    if persona_tiene_pedidos_o_entregas(person_id):
        persona.activo = False
        session.commit()
        return True, "desactivado", "La persona tiene registros asociados. Se marcó como inactiva."

    # Si no tiene registros históricos, se elimina físicamente
    session.delete(persona)
    session.commit()
    return True, "eliminado", "La persona fue eliminada correctamente."



def activar_personal(person_id: int):
    """Activa nuevamente a una persona (activo = True)."""
    session = db.session
    persona = session.query(Personal).get(person_id)

    if not persona:
        return False, "La persona no existe."

    persona.activo = True
    session.commit()
    return True, persona


def importar_personal_csv(file_stream):
    reporte = {
        "procesados": 0,
        "importados": 0,
        "rechazados_cant": 0,
        "errores_detalle": []
    }

    # Mapeos de nombres a IDs (Nombre -> ID)
    mapa_sectores = {s.nombre.strip().lower(): s.id for s in db.session.query(Sectores).all()}
    mapa_tipos_personal = {tp.nombre.strip().lower(): tp.id for tp in db.session.query(TipoPersonal).all()}
    mapa_tipos_menu = {tm.nombre.strip().lower(): tm.id for tm in db.session.query(TipoMenu).all()}

    # 2. Parsear el archivo CSV
    stream = io.TextIOWrapper(file_stream, encoding='utf-8-sig')
    reader = csv.DictReader(stream)

    for i, fila in enumerate(reader, start=2):
        reporte["procesados"] += 1

        dni = fila.get("dni", "").strip()
        nombre = fila.get("nombre", "").strip()
        apellido = fila.get("apellido", "").strip()
        
        nombre_tipo_personal = fila.get("tipo_personal", "").strip().lower()
        nombre_sector = fila.get("sector", "").strip().lower()
        nombre_tipo_menu = fila.get("tipo_menu", "").strip().lower()

        # Pre-mapeo de nombres del CSV a sus IDs en BD
        tipo_personal_id = mapa_tipos_personal.get(nombre_tipo_personal)
        sector_id = mapa_sectores.get(nombre_sector) if nombre_sector else None
        tipo_menu_id = mapa_tipos_menu.get(nombre_tipo_menu) if nombre_tipo_menu else None

        # Si mandaron texto en sector o menú pero no existe en los mapas, rechazamos temprano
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

        # 3. Armar el payload para la función de validación
        payload = {
            "dni": dni,
            "firstname": nombre,
            "lastname": apellido,
            "staff_type_id": tipo_personal_id,
            "sector_id": sector_id,
            "menu_type_id": tipo_menu_id,
            "is_active": True
        }

        es_valido, errores_dict, cleaned_data = validate_person_payload(payload, db.session)

        if not es_valido:
            # Unificamos los errores devueltos por el validador
            mensaje_error = " | ".join(f"{campo}: {msj}" for campo, msj in errores_dict.items())
            reporte["rechazados_cant"] += 1
            reporte["errores_detalle"].append({
                "fila": i,
                "dni": dni,
                "error": mensaje_error
            })
            continue

        # 5. Si es válido, instanciamos usando cleaned_data
        nueva_persona = Personal(
            dni=cleaned_data["dni"],
            nombre=cleaned_data["firstname"],
            apellido=cleaned_data["lastname"],
            tipo_personal_id=cleaned_data["staff_type_id"],
            sector_id=cleaned_data.get("sector_id"),
            tipo_menu_id=cleaned_data["menu_type_id"],
            activo=cleaned_data["is_active"]
        )
        db.session.add(nueva_persona)
        reporte["importados"] += 1

    # 6. Guardar en la base de datos
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        reporte["importados"] = 0
        reporte["rechazados_cant"] = reporte["procesados"]
        reporte["errores_detalle"].append({
            "fila": 0,
            "dni": "-",
            "error": f"Error al guardar en la base de datos: {str(e)}"
        })

    return reporte
