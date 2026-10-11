import re
from src.core.models.tipo_menu import TipoMenu
from src.core.models.personal import Personal
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.sectores import Sectores



def validate_person_payload(payload, session, existing_person=None):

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

    # Convertir IDs a enteros si vienen como string o int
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
        query = session.query(Personal).filter(Personal.dni == dni)
        if existing_person:
            query = query.filter(Personal.id != existing_person.id)
        if query.first():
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
        staff_type = session.get(TipoPersonal, staff_type_id)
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
            # Comprobación estricta de None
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