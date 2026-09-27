from src.core.models.personal import Personal
from src.core.Repository.personal_repository import obtener_personal_por_id
from src.core.Repository.tipos_personal_repository import obtener_tipo_personal_por_nombre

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