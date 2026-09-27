from flask import Blueprint, jsonify, session
from src.core.services.personal_service import (
    obtener_personal_por_id,
    verificar_acceso_personal
)

bp = Blueprint('personal_api', __name__, url_prefix='/api/personnel')

@bp.get('/<int:person_id>')
def obtener_persona(person_id: int):

    persona = obtener_personal_por_id(person_id)
    
    if persona is None:
        return jsonify({"error": "La persona solicitada no existe"}), 404

    usuario_actual = {
        "rol": session.get("user_role"),
        "sector_id": session.get("user_sector_id")
    }

    tiene_acceso = verificar_acceso_personal(persona, usuario_actual)
 
    if not tiene_acceso:
        return jsonify({"error": "No posee los permisos para consultar datos de personal fuera de su sector"}), 403

    return jsonify({
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "tipo_personal_id": persona.tipo_personal_id,
        "sector_id": persona.sector_id,
        "tipo_menu_id": persona.tipo_menu_id,
        "activo": persona.activo,
        "created_at": persona.created_at.isoformat() if persona.created_at else None,
        "updated_at": persona.updated_at.isoformat() if persona.updated_at else None
    }), 200