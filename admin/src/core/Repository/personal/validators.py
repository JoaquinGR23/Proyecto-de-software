import re
from src.core.models.tipo_menu import TipoMenu
from src.core.models.personal import Personal
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.sectores import Sectores


def validate_person_payload(payload, session, existing_person=None):
    """
    Valida formato, unicidad y existencia de relaciones para la creación/edición de personal.
    """
    errors = {}
    cleaned_data = {}

    # --- 1. Extraer y sanitizar campos básicos ---
    dni = str(payload.get("dni", "")).strip()
    firstname = str(payload.get("firstname", "")).strip()
    lastname = str(payload.get("lastname", "")).strip()
    staff_type_id = payload.get("staff_type_id")
    menu_type_id = payload.get("menu_type_id")
    sector_id = payload.get("sector_id")
    is_active = payload.get("is_active", True)

    # --- 2. Validar DNI ---
    if not dni:
        errors["dni"] = "El DNI es un campo obligatorio."
    elif not re.match(r"^\d{7,8}$", dni):
        errors["dni"] = "El DNI debe contener entre 7 y 8 dígitos numéricos."
    else:
        # Validar unicidad de DNI
        query = session.query(Personal).filter(Personal.dni == dni)
        if existing_person:
            query = query.filter(Personal.id != existing_person.id)
        if query.first():
            errors["dni"] = "Ya existe una persona registrada con ese DNI."
        else:
            cleaned_data["dni"] = dni

    # --- 3. Validar Nombre y Apellido ---
    if not firstname:
        errors["firstname"] = "El nombre es un campo obligatorio."
    else:
        cleaned_data["firstname"] = firstname

    if not lastname:
        errors["lastname"] = "El apellido es un campo obligatorio."
    else:
        cleaned_data["lastname"] = lastname

    # --- 4. Validar Tipo de Personal ---
    staff_type = None
    if not staff_type_id:
        errors["staff_type_id"] = "Debe seleccionar un tipo de personal."
    else:
        staff_type = session.get(TipoPersonal, staff_type_id)
        if not staff_type:
            errors["staff_type_id"] = "El tipo de personal seleccionado no existe."
        else:
            cleaned_data["staff_type_id"] = staff_type.id

    # --- 5. Validar Tipo de Menú ---
    if not menu_type_id:
        errors["menu_type_id"] = "Debe seleccionar un tipo de menú predeterminado."
    else:
        menu_type = session.get(TipoMenu, menu_type_id)
        if not menu_type:
            errors["menu_type_id"] = "El tipo de menú seleccionado no existe."
        else:
            cleaned_data["menu_type_id"] = menu_type.id

    # --- 6. Validar Sector según Tipo de Personal ---
    if staff_type is None:
        errors["staff_type_id"] = "El tipo de personal seleccionado no existe."
    else:
        # Acceso seguro a .nombre
        is_fixed_staff = staff_type.nombre.lower() in ["personal fijo", "fijo"]
        is_resident = staff_type.nombre.lower() in ["residente", "residentes"]

        if is_fixed_staff:
            if not sector_id:
                errors["sector_id"] = "El sector es obligatorio para el Personal Fijo."
            else:
                sector = session.get(Sectores, sector_id)
                if not sector:
                    errors["sector_id"] = "El sector seleccionado no existe."
                else:
                    cleaned_data["sector_id"] = sector.id

        elif is_resident:
            # Para residente el sector es opcional
            if sector_id:
                sector = session.get(Sectores, sector_id)
                if not sector:
                    errors["sector_id"] = "El sector seleccionado no existe."
                else:
                    cleaned_data["sector_id"] = sector.id
            else:
                cleaned_data["sector_id"] = None

    cleaned_data["is_active"] = bool(is_active)

    is_valid = len(errors) == 0
    return is_valid, errors, cleaned_data