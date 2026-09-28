from flask import Blueprint, jsonify, request, session
from src.core.Repository.personal_repository import listar_personal, obtener_personal_por_id

personal_api_bp = Blueprint('personal_api', __name__, url_prefix='/api/v1/personnel')

@personal_api_bp.route('', methods=['GET'])
def api_listar_personal():

    filtros = {
        'dni': request.args.get('dni', type=str),
        'nombre': request.args.get('nombre', type=str),
        'sector': request.args.get('sector', type=int),
        'tipo_personal': request.args.get('tipo_personal', type=int),
        'tipo_menu': request.args.get('tipo_menu', type=int),
        'estado': request.args.get('estado', type=str)
    }
    filtros_activos = {k: v for k, v in filtros.items() if v is not None and v != ''}
    lista = listar_personal(filtros_activos)

    resultado = [
        {
            "id": p.id, 
            "dni": p.dni, 
            "nombre": p.nombre, 
            "apellido": p.apellido,
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "sector": p.sector.nombre if p.sector else "Sin sector (Residente)",
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        }
        for p in lista
    ]
    return jsonify(resultado)

@personal_api_bp.route('<int:person_id>', methods=['GET'])
def api_obtener_personal(person_id):

    persona = obtener_personal_por_id(person_id)
    if not persona:
        return jsonify({"error": "Persona no encontrada"}), 404

    rol_actual = session.get("rol_nombre")
   

    # Regla de negocio para Jefe de Servicio
    if rol_actual == "Jefe de Servicio":
        sector_usuario =  session.get("sector_id")
        if (persona.tipo_personal.nombre == "Residente"): 
            es_residente = True
        else:
            es_residente=False
        
        pertenece_al_sector = (persona.sector_id == sector_usuario)

        if not pertenece_al_sector and not es_residente:
            return jsonify({"error": "No posee permisos para ver personal de otro sector"}), 403

    return jsonify({
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "tipo_personal": persona.tipo_personal.nombre,
        "sector": persona.sector.nombre if persona.sector else "Sin sector (Residente)",
        "tipo_menu": persona.tipo_menu.nombre if persona.tipo_menu else None,
        "activo": persona.activo,
    }), 200