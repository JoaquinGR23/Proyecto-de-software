from src.core.models.personal import Personal
from src.core.Repository.personal_repository import obtener_personal_por_id, listar_personal, buscar_personal_api
from src.core.Repository.tipos_personal_repository import obtener_tipo_personal_por_nombre
from typing import Dict, Optional, Any

def buscar_persona_por_id(person_id: int) -> Personal | None:
    return obtener_personal_por_id(person_id)

def verificar_acceso_personal(persona: Personal, usuario_logueado: dict) -> bool:
    rol = usuario_logueado.get("rol")
    
    if rol == "Jefe de Servicio":
        sector_usuario_id = usuario_logueado.get("sector_id")
        
        es_mismo_sector = (
            persona.sector_id is not None and 
            persona.sector_id == sector_usuario_id
        )
        
        tipo_residente = obtener_tipo_personal_por_nombre("Residente")
        es_residente = (
            tipo_residente is not None and 
            persona.tipo_personal_id == tipo_residente.id
        )

        return es_mismo_sector or es_residente

    # Para 'Servicio de Alimentación', 'Sector Comedor', etc.
    return True

def listar_todo_el_personal():
    """Retorna la lista completa de personas registradas sin filtros."""
    return listar_personal()

def buscar_personal_para_api(usuario_actual: Dict[str, Any], params: Dict[str, Any]):
    rol = usuario_actual.get("rol")
    
    # 1. Regla de visibilidad según Rol
    sector_restringido = None
    sector_id = params.get("sector_id")

    if rol == "Jefe de Servicio":
        # Forzar restricción al sector del Jefe de Servicio
        sector_restringido = usuario_actual.get("sector_id")
        sector_id = None  # Ignorar lo que pida por parámetro

    # 2. Estado activo por defecto (a menos que explícitamente pase otro estado)
    activo = params.get("activo", True)

    # 3. Paginación máxima de 25
    page = params.get("page", 1)
    per_page = min(params.get("per_page", 25), 25)

    return buscar_personal_api(
        page=page,
        per_page=per_page,
        dni=params.get("dni"),
        query=params.get("query"),
        sector_id=sector_id,
        sector_restringido_jefe=sector_restringido,
        staff_type_id=params.get("staff_type_id"),
        activo=activo
    )